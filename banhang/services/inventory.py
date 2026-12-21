from django.db import transaction
from django.db.models import BigIntegerField, Sum
from django.db.models.functions import Cast

from banhang.models import BienDongKho, ChiTietDonHang, BienTheSanPham
from .errors import Problem, find


def _totals(query, value):
    return {
        row["bien_the_san_pham_id"]: row["total"]
        for row in query.order_by().values("bien_the_san_pham_id").annotate(total=Sum(Cast(value, BigIntegerField())))
    }


def balances(product_ids):
    ids = list(dict.fromkeys(product_ids))
    physical, held = {}, {}
    for index in range(0, len(ids), 1000):
        batch = ids[index:index + 1000]
        physical.update(_totals(BienDongKho.objects.filter(bien_the_san_pham_id__in=batch), "chenh_lech"))
        held.update(_totals(ChiTietDonHang.objects.filter(bien_the_san_pham_id__in=batch), "so_luong_dang_giu"))
    return {
        pk: {
            "ton_thuc_te": physical.get(pk, 0),
            "dang_giu": held.get(pk, 0),
            "kha_dung": physical.get(pk, 0) - held.get(pk, 0),
        }
        for pk in ids
    }


def lock_products(ids):
    # Các luồng ghi dùng cùng thứ tự khóa SKU để tránh tranh chấp chéo.
    return {pk: find(BienTheSanPham.objects.select_for_update(), pk=pk) for pk in sorted(set(ids))}


@transaction.atomic
def record_manual(actor, product_id, kind, amount, reason):
    product = find(BienTheSanPham.objects.select_for_update(), pk=product_id)
    if amount == 0 or (kind == "NHAP" and amount < 0) or (kind == "XUAT" and amount > 0):
        raise Problem("invalid_stock_change", "Số lượng thay đổi không phù hợp với loại biến động.")
    if balances([product.pk])[product.pk]["kha_dung"] + amount < 0:
        raise Problem("insufficient_stock", "Tồn khả dụng không đủ cho thao tác này.", 409)
    return BienDongKho.objects.create(
        bien_the_san_pham=product, loai=kind, chenh_lech=amount, nguoi_thao_tac=actor, ly_do=reason,
    )


def ship(order, lines, actor):
    """Chuyển hàng giữ sang xuất kho, hoặc bàn giao lại hàng còn ngoài kho."""
    lock_products(line.bien_the_san_pham_id for line in lines)
    retry = order.trang_thai_don_hang_id == "GIAO_THAT_BAI"
    for line in lines:
        amount = line.so_luong_dang_giu
        if retry:
            # Xuất bổ sung phần đã nhập lại kho. Phần còn ở đơn vị giao hàng đã được ghi xuất.
            movements = BienDongKho.objects.filter(don_hang_id=order.pk, bien_the_san_pham_id=line.bien_the_san_pham_id)
            outside = -sum(movements.values_list("chenh_lech", flat=True))
            amount = line.so_luong - outside
            if amount < 0 or balances([line.bien_the_san_pham_id])[line.bien_the_san_pham_id]["kha_dung"] < amount:
                raise Problem("insufficient_stock", "Tồn khả dụng không đủ để giao lại.", 409)
        elif amount != line.so_luong:
            raise Problem("reservation_conflict", "Số lượng giữ đã thay đổi. Hãy kiểm tra lại đơn.", 409)
        if amount:
            BienDongKho.objects.create(
                bien_the_san_pham_id=line.bien_the_san_pham_id, don_hang_id=order.pk, loai="XUAT",
                chenh_lech=-amount, nguoi_thao_tac=actor, ly_do="Giao lại đơn" if retry else "Bàn giao đơn",
            )
    if not retry:
        ChiTietDonHang.objects.filter(don_hang=order).update(so_luong_dang_giu=0)


def release(order, lines):
    lock_products(line.bien_the_san_pham_id for line in lines)
    ChiTietDonHang.objects.filter(don_hang=order, so_luong_dang_giu__gt=0).update(so_luong_dang_giu=0)


def accept_return(order, actor, product_id, amount, reason):
    if order.trang_thai_don_hang_id != "GIAO_THAT_BAI":
        raise Problem("invalid_order_state", "Chỉ nhận hàng hoàn ở đơn giao thất bại.", 409)
    find(ChiTietDonHang.objects, don_hang=order, bien_the_san_pham_id=product_id)
    lock_products([product_id])
    changes = BienDongKho.objects.filter(don_hang_id=order.pk, bien_the_san_pham_id=product_id)
    outstanding = -sum(changes.values_list("chenh_lech", flat=True))
    if amount > outstanding:
        raise Problem("invalid_return", "Số hàng hoàn vượt quá số còn ngoài kho.", 409)
    return BienDongKho.objects.create(
        bien_the_san_pham_id=product_id, don_hang_id=order.pk, loai="NHAN_HANG_HOAN",
        chenh_lech=amount, nguoi_thao_tac=actor, ly_do=reason,
    )

