from collections import Counter, defaultdict
from datetime import timedelta

from django.db.models import BigIntegerField, OuterRef, Subquery, Sum
from django.db.models.functions import Cast
from django.utils import timezone

from banhang.models import BienDongKho, BienTheSanPham, ChiTietDonHang, LichSuDonHang, TaiKhoan
from . import accounts, catalog, inventory


def _buckets(start, end):
    """Lập kỳ liền nhau để biểu đồ vẫn hiển thị những ngày không có giao dịch."""
    span = (end - start).days + 1
    unit = "ngay" if span <= 31 else "tuan" if span <= 93 else "thang"
    rows, by_day = [], {}
    day = start
    while day <= end:
        if unit == "thang":
            next_month = (day.replace(day=28) + timedelta(days=4)).replace(day=1)
            until = min(end, next_month - timedelta(days=1))
        else:
            until = min(end, day + timedelta(days=6 if unit == "tuan" else 0))
        row = {
            "tu_ngay": day, "den_ngay": until, "tien_da_thu": catalog.ZERO, "so_giao_dich": 0, "so_don": 0,
            "so_luong_ban": 0, "ton_cuoi_ky": 0,
        }
        rows.append(row)
        while day <= until:
            by_day[day] = row
            day += timedelta(days=1)
    return unit, rows, by_day


def _record_receipts(receipts, by_day):
    customer_totals = defaultdict(lambda: {"tien_da_thu": catalog.ZERO, "don": set(), "mua_gan_nhat_luc": None})
    order_ids = set()
    values = receipts.values_list(
        "thanh_toan_luc", "so_tien", "don_hang_id", "don_hang__thong_tin_ca_nhan__tai_khoan_id",
    )
    for timestamp, amount, order_id, customer_id in values.iterator():
        row = by_day[timezone.localdate(timestamp)]
        row["tien_da_thu"] += amount
        row["so_giao_dich"] += 1
        order_ids.add(order_id)
        if customer_id is not None:
            customer = customer_totals[customer_id]
            customer["tien_da_thu"] += amount
            customer["don"].add(order_id)
            previous = customer["mua_gan_nhat_luc"]
            customer["mua_gan_nhat_luc"] = max(previous, timestamp) if previous else timestamp
    return customer_totals, len(order_ids)


def _top_customers(totals):
    ranking = sorted(totals, key=lambda pk: (-totals[pk]["tien_da_thu"], -len(totals[pk]["don"]), pk))[:10]
    names = dict(TaiKhoan.objects.filter(pk__in=ranking).annotate(
        ten_ho_so=accounts.active_profile_name("pk"),
    ).values_list("pk", "ten_ho_so"))
    return [{
        "tai_khoan_id": pk, "ho_ten": names.get(pk) or f"Khách hàng #{pk}",
        "tien_da_thu": totals[pk]["tien_da_thu"], "so_don_da_thu": len(totals[pk]["don"]),
        "mua_gan_nhat_luc": totals[pk]["mua_gan_nhat_luc"],
    } for pk in ranking]


def _record_deliveries(first, last, by_day):
    # Ghi nhận theo lần giao thành công đầu tiên của mỗi đơn, kể cả đơn tạo ở kỳ trước.
    delivered = LichSuDonHang.objects.filter(
        don_hang_id=OuterRef("don_hang_id"), trang_thai_sau_id="GIAO_THANH_CONG",
    ).order_by("chuyen_trang_thai_luc").values("chuyen_trang_thai_luc")[:1]
    lines = ChiTietDonHang.objects.annotate(giao_luc=Subquery(delivered)).filter(giao_luc__gte=first, giao_luc__lt=last)
    products = Counter()
    for timestamp, product_id, name, quantity in lines.values_list(
        "giao_luc", "bien_the_san_pham__san_pham_id", "bien_the_san_pham__san_pham__ten_san_pham", "so_luong",
    ).iterator():
        by_day[timezone.localdate(timestamp)]["so_luong_ban"] += quantity
        products[product_id, name] += quantity
    ranking = sorted(products, key=lambda key: (-products[key], key[0]))[:10]
    return [{"san_pham_id": pk, "ten_san_pham": name, "so_luong_ban": products[pk, name]} for pk, name in ranking]


def _record_stock(first, last, rows, by_day):
    # Hàng đang giữ không làm thay đổi tồn vật lý. Lấy tồn đầu kỳ từ sổ biến động trước ngày lọc.
    physical = BienDongKho.objects.filter(ghi_so_luc__lt=first).aggregate(
        total=Sum(Cast("chenh_lech", BigIntegerField()), default=0),
    )["total"]
    changes = BienDongKho.objects.filter(ghi_so_luc__gte=first, ghi_so_luc__lt=last)
    for timestamp, delta in changes.values_list("ghi_so_luc", "chenh_lech").iterator():
        by_day[timezone.localdate(timestamp)]["ton_cuoi_ky"] += delta
    for row in rows:
        physical += row["ton_cuoi_ky"]
        row["ton_cuoi_ky"] = physical


def _current_stock():
    thresholds = dict(BienTheSanPham.objects.values_list("pk", "nguong_canh_bao"))
    stock = inventory.balances(thresholds)
    return {
        "ton_thuc_te": sum(item["ton_thuc_te"] for item in stock.values()),
        "dang_giu": sum(item["dang_giu"] for item in stock.values()),
        "kha_dung": sum(item["kha_dung"] for item in stock.values()),
        "so_sku_canh_bao": sum(item["kha_dung"] <= thresholds[pk] for pk, item in stock.items()),
        "thoi_diem": timezone.now(),
    }


def overview(start, end, first, last, orders, receipts):
    unit, rows, by_day = _buckets(start, end)
    states = Counter()
    for timestamp, state in orders.values_list("dat_luc", "trang_thai_don_hang_id").iterator():
        by_day[timezone.localdate(timestamp)]["so_don"] += 1
        states[state] += 1
    customers, paid_orders = _record_receipts(receipts, by_day)
    best_sellers = _record_deliveries(first, last, by_day)
    _record_stock(first, last, rows, by_day)
    total = sum((row["tien_da_thu"] for row in rows), catalog.ZERO)
    return {
        "don_vi_thoi_gian": unit, "items": rows, "tong_thu": total, "tong_don": sum(states.values()),
        "so_don_da_thu": paid_orders, "so_don_huy": states["DA_HUY"],
        "thu_trung_binh": catalog.money(total / paid_orders) if paid_orders else catalog.ZERO,
        "so_khach_mua": len(customers), "so_khach_mua_lai": sum(len(row["don"]) > 1 for row in customers.values()),
        "tong_giao_thanh_cong": sum(row["so_luong_ban"] for row in rows),
        "top_khach_hang": _top_customers(customers), "top_san_pham": best_sellers, "ton_hien_tai": _current_stock(),
    }
