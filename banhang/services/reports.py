from collections import Counter, defaultdict
from datetime import datetime, time, timedelta

from django.db.models import Count, F
from django.utils import timezone

from banhang.models import BienDongKho, DonHang, LichSuDonHang, BienTheSanPham, ThanhToan, YeuCauHoTro
from . import business_reports, catalog, inventory, orders
from .errors import Problem

KINDS = ("tong-quan", "doanh-thu", "don-hang", "ton-kho", "hieu-qua")


def local_period(start, end):
    if start > end or end - start > timedelta(days=365) or start.year == 1 or end.year >= 9999:
        raise Problem("invalid_period", "Kỳ báo cáo phải hợp lệ và tối đa 366 ngày.")
    tz = timezone.get_current_timezone()
    return (
        timezone.make_aware(datetime.combine(start, time.min), tz),
        timezone.make_aware(datetime.combine(end + timedelta(days=1), time.min), tz),
    )


def _day(timestamp):
    return timezone.localtime(timestamp).date().isoformat()


def report(kind, start, end, channel=None, category=None):
    first, last = local_period(start, end)
    results = {"tu_ngay": start, "den_ngay": end, "kenh": channel, "danh_muc_id": category, "loai": kind}
    if kind == "ton-kho":
        query = BienTheSanPham.objects.order_by("pk")
        if category is not None:
            query = query.filter(san_pham__danh_muc_id=category)
        products = list(query.values("pk", "sku", "mau_sac", "kich_co", "nguong_canh_bao", ten_san_pham=F("san_pham__ten_san_pham")))
        # SQL Server giới hạn số tham số trong một truy vấn.
        stock = {}
        ids = [product["pk"] for product in products]
        for index in range(0, len(ids), 1000):
            stock.update(inventory.balances(ids[index:index + 1000]))
        items = [
            {**product, **stock[product["pk"]],
             "canh_bao": stock[product["pk"]]["kha_dung"] <= product["nguong_canh_bao"]}
            for product in products
        ]
        changes = BienDongKho.objects.filter(ghi_so_luc__gte=first, ghi_so_luc__lt=last, bien_the_san_pham_id__in=query.values("pk"))
        results.update(items=items, thoi_diem_ton=timezone.now(), so_sku_canh_bao=sum(row["canh_bao"] for row in items),
                       so_but_toan_trong_ky=changes.count())
        return results

    order_query = DonHang.objects.filter(dat_luc__gte=first, dat_luc__lt=last)
    receipts = ThanhToan.objects.filter(trang_thai="THANH_CONG", thanh_toan_luc__gte=first, thanh_toan_luc__lt=last)
    if channel:
        order_query = order_query.filter(kenh_thanh_toan=channel)
        receipts = receipts.filter(don_hang__kenh_thanh_toan=channel)
    if kind == "tong-quan":
        results.update(business_reports.overview(start, end, first, last, order_query, receipts))
    elif kind == "doanh-thu":
        daily = defaultdict(lambda: {"so_giao_dich": 0, "tien_da_thu": catalog.ZERO})
        for timestamp, amount in receipts.values_list("thanh_toan_luc", "so_tien").iterator():
            row = daily[_day(timestamp)]
            row["tien_da_thu"] += amount
            row["so_giao_dich"] += 1
        results.update(items=[{"ngay": day, **summary} for day, summary in sorted(daily.items())],
                       tong_thu=sum((row["tien_da_thu"] for row in daily.values()), catalog.ZERO))
    elif kind == "don-hang":
        daily = Counter(_day(date) for date in order_query.values_list("dat_luc", flat=True).iterator())
        states = Counter(order_query.values_list("trang_thai_don_hang_id", flat=True).iterator())
        results.update(items=[{"ngay": day, "so_don": count} for day, count in sorted(daily.items())],
                       tong_don=sum(states.values()), theo_trang_thai={state: states[state] for state in orders.ORDER_STATES})
    else:
        changes = LichSuDonHang.objects.filter(
            chuyen_trang_thai_luc__gte=first, chuyen_trang_thai_luc__lt=last, nguoi_thao_tac__isnull=False,
            trang_thai_sau_id__in=("DANG_XU_LY", "GIAO_THANH_CONG", "GIAO_THAT_BAI"),
        )
        if channel:
            changes = changes.filter(don_hang__kenh_thanh_toan=channel)
        items = list(changes.values("nguoi_thao_tac_id", "trang_thai_sau_id").annotate(
            so_thao_tac=Count("pk"),
        ).order_by("nguoi_thao_tac_id", "trang_thai_sau_id"))
        results.update(items=items, so_don_tao=order_query.count(), so_giao_thu=receipts.count(),
                       so_yeu_cau_ho_tro=YeuCauHoTro.objects.filter(gui_luc__gte=first, gui_luc__lt=last).count())
    return results

