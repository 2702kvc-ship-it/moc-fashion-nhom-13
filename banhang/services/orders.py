from datetime import timedelta
from uuid import uuid4

from django.conf import settings
from django.core import signing
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from banhang.models import (
    ChiTietDonHang, ChiTietGioHang, DonHang, GioHang, KhuyenMai, LichSuDonHang,
    ThanhToan, YeuCauHuyDon,
)
from . import accounts, cart, catalog, inventory, notifications
from .errors import Problem, find

PRE_SHIP = ("CHO_THANH_TOAN", "CHO_XAC_NHAN", "DANG_XU_LY")
SHIPPING = {"TIEU_CHUAN": (30000, 799000), "NHANH": (50000, None)}
STAFF_TRANSITIONS = {
    "CHO_XAC_NHAN": {"DANG_XU_LY"},
    "DANG_XU_LY": {"DANG_GIAO"},
    "DANG_GIAO": {"GIAO_THANH_CONG", "GIAO_THAT_BAI"},
    "GIAO_THAT_BAI": {"DANG_GIAO"},
}
ORDER_STATES = (*PRE_SHIP, "DANG_GIAO", "GIAO_THANH_CONG", "GIAO_THAT_BAI", "HOAN_THANH", "DA_HUY", "HET_HAN")
ACTIVE_PAYMENT = ("KHOI_TAO", "CHO_KET_QUA", "DANG_DOI_SOAT")


def scoped(account):
    return DonHang.objects.filter(thong_tin_ca_nhan__tai_khoan_id=account.pk)


def order_lines(order):
    return ChiTietDonHang.objects.filter(don_hang=order).order_by("bien_the_san_pham_id")


def total(order):
    return catalog.money(order.phi_van_chuyen + sum(
        qty * price - discount for qty, price, discount in order_lines(order).values_list(
            "so_luong", "don_gia_ban_dau", "tien_giam",
        )
    ))


def calculate(account, shipping, coupon, *, lock=False):
    selected = list(cart.cart_lines(account).filter(da_chon=True))
    if not selected:
        raise Problem("empty_checkout", "Hãy chọn sản phẩm trong giỏ hàng.")
    products = inventory.lock_products(line.bien_the_san_pham_id for line in selected) if lock else {
        line.bien_the_san_pham_id: line.bien_the_san_pham for line in selected
    }
    stock = inventory.balances(products)
    promo_ids = {item.khuyen_mai_id for item in products.values() if item.khuyen_mai_id is not None}
    promotions = {
        pk: KhuyenMai.objects.select_for_update().get(pk=pk) for pk in sorted(promo_ids)
    } if lock else KhuyenMai.objects.in_bulk(promo_ids)
    now = timezone.now()
    special = next((promo for promo in promotions.values() if promo.ma_giam_gia == coupon), None) if coupon else None
    subtotal = sum(products[line.bien_the_san_pham_id].gia_ban * line.so_luong for line in selected)
    if coupon and (special is None or not catalog.active(special, now) or subtotal < special.gia_tri_don_toi_thieu):
        raise Problem("coupon_unavailable", "Mã giảm giá không áp dụng được cho giỏ hiện tại.", 409)
    shipping_fee, free_from = SHIPPING[shipping]
    shipping_fee = catalog.money(0 if free_from is not None and subtotal >= free_from else shipping_fee)

    items = []
    allocated = {}
    used = set()
    for line in selected:
        product = products[line.bien_the_san_pham_id]
        if not catalog.is_sellable(product):
            raise Problem("product_unavailable", "Sản phẩm đã ngừng bán.", 409, bien_the_san_pham_id=product.pk)
        if stock[product.pk]["kha_dung"] < line.so_luong:
            raise Problem("insufficient_stock", "Số lượng tồn kho đã thay đổi.", 409, bien_the_san_pham_id=product.pk)
        gross = product.gia_ban * line.so_luong
        discount = catalog.ZERO
        promo = promotions.get(product.khuyen_mai_id)
        if promo and catalog.active(promo, now) and subtotal >= promo.gia_tri_don_toi_thieu and (
            promo.ma_giam_gia is None or promo == special
        ):
            consumed = allocated.get(promo.pk, catalog.ZERO)
            candidate = (
                catalog.money(gross * promo.gia_tri_giam / 100) if promo.hinh_thuc == "PHAN_TRAM"
                else max(catalog.ZERO, promo.gia_tri_giam - consumed)
            )
            if promo.muc_giam_toi_da is not None:
                candidate = min(candidate, max(catalog.ZERO, promo.muc_giam_toi_da - consumed))
            discount = min(gross, candidate)
            allocated[promo.pk] = consumed + discount
            if discount:
                used.add(promo.pk)
        items.append({
            "bien_the_san_pham_id": product.pk, "so_luong": line.so_luong, "don_gia_ban_dau": product.gia_ban,
            "tien_giam": discount,
        })
    if special and special.pk not in used:
        raise Problem("coupon_unavailable", "Mã giảm giá không tạo ưu đãi cho giỏ hiện tại.", 409)
    discounts = sum(item["tien_giam"] for item in items)
    return {
        "items": items, "tam_tinh": catalog.money(subtotal), "tien_giam": catalog.money(discounts),
        "phi_van_chuyen": shipping_fee, "tong_tien": catalog.money(subtotal - discounts + shipping_fee),
    }, used


def quote_fingerprint(account, payload, shipping, coupon, channel):
    return [
        account.pk, shipping, coupon, channel, str(payload["phi_van_chuyen"]),
        [[item["bien_the_san_pham_id"], item["so_luong"], str(item["don_gia_ban_dau"]), str(item["tien_giam"])]
         for item in payload["items"]],
    ]


def quote(account, shipping, coupon, channel):
    data, _ = calculate(account, shipping, coupon)
    data["xac_nhan_gia"] = signing.dumps(quote_fingerprint(account, data, shipping, coupon, channel), salt="checkout")
    return data


def change_state(order, state, actor=None, note=None):
    previous = order.trang_thai_don_hang_id
    DonHang.objects.filter(pk=order.pk).update(trang_thai_don_hang_id=state)
    order.trang_thai_don_hang_id = state
    LichSuDonHang.objects.create(
        don_hang=order, trang_thai_truoc_id=previous, trang_thai_sau_id=state, nguoi_thao_tac=actor, ghi_chu=note,
    )
    title = "Thanh toán đã được xác nhận" if state == "CHO_XAC_NHAN" else order.trang_thai_don_hang.ten_trang_thai
    notify_order(order, title)


def notify_order(order, title):
    notifications.publish(
        order.thong_tin_ca_nhan.tai_khoan_id, title, f"Đơn {order.ma_don_hang}", f"/account/orders/{order.pk}/",
    )


@transaction.atomic
def checkout(account, *, shipping, coupon, channel, confirmation, address_id, address, note):
    user_cart = cart.lock_cart(account)
    payload, promotions = calculate(account, shipping, coupon, lock=True)
    try:
        confirmed = signing.loads(confirmation, salt="checkout", max_age=900)
    except signing.BadSignature:
        confirmed = None
    if confirmed != quote_fingerprint(account, payload, shipping, coupon, channel):
        raise Problem("quote_changed", "Giỏ, giá hoặc phí đã thay đổi. Hãy lấy báo giá mới để xác nhận lại.", 409)
    if channel == "TRUC_TUYEN" and payload["tong_tien"] <= 0:
        raise Problem("zero_online_total", "Chọn COD để đặt đơn có tổng tiền bằng 0.")
    recipient = (find(accounts.active_profiles(account, "GIAO_NHAN"), pk=address_id)
                 if address_id else accounts.create_address(account, address, make_default=False))
    now = timezone.now()
    order = DonHang.objects.create(
        ma_don_hang=f"MOC-{uuid4().hex[:20].upper()}", thong_tin_ca_nhan=recipient,
        phuong_thuc_van_chuyen=shipping, phi_van_chuyen=payload["phi_van_chuyen"],
        ghi_chu=note, kenh_thanh_toan=channel, dat_luc=now,
        trang_thai_don_hang_id="CHO_THANH_TOAN" if channel == "TRUC_TUYEN" else "CHO_XAC_NHAN",
        het_han_giu_hang_luc=now + timedelta(minutes=settings.MOC_PAYMENT_HOLD_MINUTES)
        if channel == "TRUC_TUYEN" else None,
    )
    ChiTietDonHang.objects.bulk_create([
        ChiTietDonHang(don_hang=order, so_luong_dang_giu=item["so_luong"], **item)
        for item in payload["items"]
    ])
    KhuyenMai.objects.filter(pk__in=promotions).update(so_luot_da_dung=F("so_luot_da_dung") + 1)
    LichSuDonHang.objects.create(
        don_hang=order, trang_thai_sau_id=order.trang_thai_don_hang_id, nguoi_thao_tac=account, ghi_chu="Đặt hàng",
    )
    ChiTietGioHang.objects.filter(gio_hang=user_cart, da_chon=True).delete()
    notify_order(order, "Mộc Fashion đã nhận đơn")
    GioHang.objects.filter(pk=user_cart.pk).update(cap_nhat_luc=now)
    notifications.after_commit("Mộc Fashion đã nhận đơn", f"Mã đơn {order.ma_don_hang}.", account.email)
    return order


@transaction.atomic
def request_cancel(account, order_id, reason):
    order = owned_locked(account, order_id)
    if order.trang_thai_don_hang_id not in PRE_SHIP:
        raise Problem("invalid_order_state", "Đơn không còn đủ điều kiện yêu cầu hủy.", 409)
    requests = YeuCauHuyDon.objects.filter(don_hang=order, trang_thai="CHO_XU_LY")
    if requests.exists():
        raise Problem("cancel_pending", "Đơn đã có yêu cầu hủy đang chờ xử lý.", 409)
    return YeuCauHuyDon.objects.create(don_hang=order, ly_do=reason)


def owned_locked(account, order_id):
    # Chỉ khóa bảng DonHang. Tránh khóa các bảng JOIN do đặc thù SELECT FOR UPDATE của SQL Server.
    order = find(DonHang.objects.select_for_update(), pk=order_id)
    if order.thong_tin_ca_nhan.tai_khoan_id != account.pk:
        raise Problem("not_found", "Không tìm thấy đơn hàng.", 404)
    return order


@transaction.atomic
def decide_cancel(actor, order_id, accept, reason):
    order = find(DonHang.objects.select_for_update(), pk=order_id)
    pending = find(YeuCauHuyDon.objects, don_hang=order, trang_thai="CHO_XU_LY")
    if accept:
        if order.trang_thai_don_hang_id not in PRE_SHIP:
            raise Problem("invalid_order_state", "Đơn đã rời kho hoặc đã đóng, không thể duyệt hủy.", 409)
        inventory.release(order, list(order_lines(order)))
        change_state(order, "DA_HUY", actor, "Chấp nhận yêu cầu hủy")
        if ThanhToan.objects.filter(don_hang=order, trang_thai="THANH_CONG").exists():
            from .support import open_refund
            open_refund(order, "Đơn đã thu tiền được duyệt hủy.")
    YeuCauHuyDon.objects.filter(pk=pending.pk).update(
        trang_thai="CHAP_NHAN" if accept else "TU_CHOI", tai_khoan=actor,
        xu_ly_luc=timezone.now(), ly_do_tu_choi=None if accept else reason,
    )
    customer_email = order.thong_tin_ca_nhan.tai_khoan.email
    notice = "Yêu cầu hủy đã được chấp nhận." if accept else f"Yêu cầu hủy bị từ chối. Lý do {reason}."
    notifications.after_commit(f"Yêu cầu hủy đơn {order.ma_don_hang}", notice, customer_email)
    return order


@transaction.atomic
def transition_staff(actor, order_id, target, note, *, receipt=None):
    order = find(DonHang.objects.select_for_update(), pk=order_id)
    previous = order.trang_thai_don_hang_id
    if target not in STAFF_TRANSITIONS.get(previous, set()):
        raise Problem("invalid_order_state", "Không thể chuyển trạng thái theo yêu cầu.", 409)
    if target in ("DANG_XU_LY", "DANG_GIAO") and YeuCauHuyDon.objects.filter(
        don_hang=order, trang_thai="CHO_XU_LY",
    ).exists():
        raise Problem("cancel_pending", "Hãy xử lý yêu cầu hủy trước khi tiếp tục.", 409)
    if order.kenh_thanh_toan == "TRUC_TUYEN" and not ThanhToan.objects.filter(
        don_hang=order, trang_thai="THANH_CONG",
    ).exists():
        raise Problem("not_paid", "Chưa có khoản thanh toán được xác minh.", 409)
    if target == "DANG_GIAO":
        inventory.ship(order, list(order_lines(order)), actor)
    elif target == "GIAO_THANH_CONG" and order.kenh_thanh_toan == "COD":
        amount = total(order)
        if amount > 0:
            if not receipt:
                raise Problem("cod_receipt_required", "Cần mã biên nhận khi xác nhận thu COD.")
            ThanhToan.objects.create(
                don_hang=order, phuong_thuc="COD", trang_thai="THANH_CONG", so_tien=amount,
                ma_giao_dich_doi_tac=receipt, thanh_toan_luc=timezone.now(), nguoi_xac_nhan=actor,
            )
    change_state(order, target, actor, note)
    return order


@transaction.atomic
def confirm_receipt(account, order_id):
    order = owned_locked(account, order_id)
    if order.trang_thai_don_hang_id != "GIAO_THANH_CONG":
        raise Problem("invalid_order_state", "Chỉ xác nhận nhận hàng khi đã giao thành công.", 409)
    change_state(order, "HOAN_THANH", account, "Khách xác nhận đã nhận hàng")
    return order


@transaction.atomic
def repeat_order(account, order_id):
    order = find(scoped(account), pk=order_id)
    if order.trang_thai_don_hang_id in PRE_SHIP:
        raise Problem("invalid_order_state", "Chỉ mua lại đơn đã qua giai đoạn xử lý ban đầu.", 409)
    cart.lock_cart(account)
    added, skipped = [], []
    for line in order_lines(order):
        try:
            cart.save_line(account, line.bien_the_san_pham_id, quantity=line.so_luong, append=True)
        except Problem as exc:
            if exc.code not in {"not_found", "insufficient_stock", "cart_limit"}:
                raise
            skipped.append({"bien_the_san_pham_id": line.bien_the_san_pham_id, "ly_do": exc.code})
        else:
            added.append(line.bien_the_san_pham_id)
    return {"da_them": added, "bo_qua": skipped}


@transaction.atomic
def expire_one(order_id):
    order = find(DonHang.objects.select_for_update(), pk=order_id)
    now = timezone.now()
    if (order.trang_thai_don_hang_id != "CHO_THANH_TOAN" or order.het_han_giu_hang_luc is None
            or order.het_han_giu_hang_luc > now):
        return False
    inventory.release(order, list(order_lines(order)))
    change_state(order, "HET_HAN", note="Hết hạn giữ hàng")
    # Giao dịch chưa rõ kết quả vẫn cần đối soát, kể cả khi hàng đã được giải phóng.
    ThanhToan.objects.filter(don_hang=order, trang_thai__in=ACTIVE_PAYMENT).update(trang_thai="DANG_DOI_SOAT")
    return True


def filter_orders(query, state, keyword):
    if state:
        query = query.filter(trang_thai_don_hang_id=state)
    if keyword:
        query = query.filter(
            Q(ma_don_hang__icontains=keyword) | Q(chitietdonhang__bien_the_san_pham__san_pham__ten_san_pham__icontains=keyword),
        ).distinct()
    return query.order_by("-dat_luc", "-pk")

