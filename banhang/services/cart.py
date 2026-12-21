from django.db import transaction
from django.db.models import Prefetch
from django.utils import timezone

from banhang.models import AnhSanPham, ChiTietGioHang, GioHang, TaiKhoan
from . import catalog, inventory
from .errors import Problem, find

MAX_QUANTITY = 99
MAX_CART_LINES = 100


def cart_lines(account):
    return ChiTietGioHang.objects.filter(gio_hang__tai_khoan=account).select_related(
        "bien_the_san_pham", "bien_the_san_pham__san_pham__danh_muc",
    ).order_by("bien_the_san_pham_id")


def snapshot(account):
    lines = list(cart_lines(account).prefetch_related(Prefetch(
        "bien_the_san_pham__anhsanpham_set", queryset=AnhSanPham.objects.order_by("thu_tu"),
    )))
    stock = inventory.balances(line.bien_the_san_pham_id for line in lines)
    items = []
    subtotal = catalog.ZERO
    for line in lines:
        product = line.bien_the_san_pham
        available = stock[product.pk]["kha_dung"]
        eligible = catalog.is_sellable(product) and line.so_luong <= available
        total = catalog.money(product.gia_ban * line.so_luong)
        images = list(product.anhsanpham_set.all())
        items.append({
            "bien_the_san_pham_id": product.pk, "san_pham_id": product.san_pham_id,
            "ten_san_pham": product.san_pham.ten_san_pham, "sku": product.sku,
            "mau_sac": product.mau_sac, "kich_co": product.kich_co,
            "so_luong": line.so_luong, "da_chon": line.da_chon, "hop_le": eligible,
            "kha_dung": available, "gia_ban": product.gia_ban, "tam_tinh": total,
            "anh_url": images[0].url if images else None,
        })
        if line.da_chon and eligible:
            subtotal += total
    return {"items": items, "tam_tinh_da_chon": subtotal}


def lock_cart(account):
    find(TaiKhoan.objects.select_for_update(), pk=account.pk)
    return GioHang.objects.get_or_create(tai_khoan=account)[0]


@transaction.atomic
def save_line(account, product_id, *, quantity=None, selected=None, append=False):
    cart = lock_cart(account)
    key = ChiTietGioHang.objects.filter(gio_hang=cart, bien_the_san_pham_id=product_id)
    current = key.first()
    if current is None and quantity is None:
        raise Problem("not_found", "Sản phẩm chưa có trong giỏ.", 404)
    if current is None and ChiTietGioHang.objects.filter(gio_hang=cart).count() >= MAX_CART_LINES:
        raise Problem("cart_limit", "Giỏ đã đạt số dòng tối đa.", 409)
    count = current.so_luong if quantity is None else quantity
    if append and current:
        count += current.so_luong
    chosen = selected if selected is not None else (current.da_chon if current else True)
    product = find(catalog.public_variants(), pk=product_id) if quantity is not None or chosen else None
    if product and not 1 <= count <= min(MAX_QUANTITY, inventory.balances([product_id])[product_id]["kha_dung"]):
        raise Problem("insufficient_stock", "Số lượng không hợp lệ hoặc vượt tồn khả dụng.", 409)
    if current:
        key.update(so_luong=count, da_chon=chosen)
    else:
        ChiTietGioHang.objects.create(gio_hang=cart, bien_the_san_pham_id=product_id, so_luong=count, da_chon=chosen)
    GioHang.objects.filter(pk=cart.pk).update(cap_nhat_luc=timezone.now())


@transaction.atomic
def remove_line(account, product_id):
    cart = lock_cart(account)
    ChiTietGioHang.objects.filter(gio_hang=cart, bien_the_san_pham_id=product_id).delete()
    GioHang.objects.filter(pk=cart.pk).update(cap_nhat_luc=timezone.now())

