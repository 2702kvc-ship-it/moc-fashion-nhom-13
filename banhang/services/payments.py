import json
from datetime import timedelta
from uuid import UUID

from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from banhang.models import DonHang, ThanhToan, TRANG_THAI_DANG_THU
from . import notifications, orders, payment_gateways as gateway
from .errors import Problem, find
from .gateways.common import Notice

TERMINAL = ("THANH_CONG", "THAT_BAI", "HET_HAN")
SEEDED_REFERENCE_PREFIX = "DEMO-"


def navigation(payment):
    if not payment.du_lieu_dieu_huong:
        return {}
    try:
        values = json.loads(payment.du_lieu_dieu_huong)
        return values if isinstance(values, dict) else {}
    except (TypeError, ValueError):
        # Dữ liệu demo cũ có thể là URL thuần.
        return {}


def display_qr(payment, values=None):
    if (payment.nha_cung_cap not in ("MOMO", "ZALOPAY") or payment.trang_thai != "CHO_KET_QUA"
            or not payment.het_han_luc or payment.het_han_luc <= timezone.now()):
        return None
    return (values if values is not None else navigation(payment)).get("qr_payload")


def public(payment, *, include_navigation=True):
    fields = ("thanh_toan_id", "phuong_thuc", "nha_cung_cap", "so_tien", "trang_thai",
              "ma_giao_dich_doi_tac", "tao_luc", "het_han_luc", "thanh_toan_luc")
    result = {field: getattr(payment, field) for field in fields}
    values = navigation(payment)
    result["khach_huy"] = payment.trang_thai == "THAT_BAI" and values.get("khach_huy") is True
    result["da_thoat_zalopay"] = payment.trang_thai == "CHO_KET_QUA" and values.get("da_thoat_zalopay") is True
    result["co_the_doi_soat"] = (
        payment.trang_thai not in TERMINAL and payment.nha_cung_cap in gateway.configured_gateways()
        and not (payment.ma_giao_dich_doi_tac or "").startswith(SEEDED_REFERENCE_PREFIX)
    )
    can_open_checkout = payment.trang_thai == "CHO_KET_QUA" or (
        payment.trang_thai == "DANG_DOI_SOAT" and payment.nha_cung_cap in gateway.simulated_providers()
    )
    if include_navigation and can_open_checkout and not result["da_thoat_zalopay"]:
        if "checkout_url" in values:
            result["checkout_url"] = values["checkout_url"]
        if payment.nha_cung_cap == "MOMO" and "qr_payload" in values:
            result["qr_payload"] = values["qr_payload"]
        if display_qr(payment, values):
            result["qr_url"] = reverse("payment-qr", args=[payment.pk])
    return result


@transaction.atomic
def _allocate(account, order_id, provider, key):
    order = orders.owned_locked(account, order_id)
    existing = ThanhToan.objects.filter(khoa_chong_trung=key).first()
    if existing:
        if existing.don_hang_id != order_id or existing.nha_cung_cap != provider:
            raise Problem("key_reused", "Mã yêu cầu đã dùng cho giao dịch khác.", 409)
        return existing, False
    now = timezone.now()
    if (order.kenh_thanh_toan != "TRUC_TUYEN" or order.trang_thai_don_hang_id != "CHO_THANH_TOAN"
            or order.het_han_giu_hang_luc is None or order.het_han_giu_hang_luc <= now):
        raise Problem("invalid_order_state", "Đơn không còn đủ điều kiện thanh toán trực tuyến.", 409)
    active = ThanhToan.objects.filter(don_hang_id=order_id, trang_thai__in=TRANG_THAI_DANG_THU).first()
    if active:
        raise Problem("payment_pending", "Hãy kiểm tra giao dịch đang có trước khi thử lại.", 409,
                      thanh_toan_id=active.pk)
    amount = orders.total(order)
    method = gateway.available().get(provider)
    if method is None:
        raise Problem("provider_unavailable", "Cổng thanh toán chưa được bật.", 409)
    if not gateway.hosted_checkout_enabled(provider):
        raise Problem("hosted_checkout_unavailable", "Tài khoản ZaloPay cần bật cổng thanh toán chuyển hướng.", 409)
    if provider not in gateway.DEMO_PROVIDERS and amount != amount.to_integral_value():
        raise Problem("amount_unsupported", "Cổng thanh toán yêu cầu số tiền VND nguyên.")
    if provider == "MOMO" and not 1000 <= amount <= 50000000:
        raise Problem("amount_unsupported", "Số tiền ngoài phạm vi giao dịch MoMo.")
    if provider == "VNPAY" and amount > 9999999999:
        raise Problem("amount_unsupported", "Số tiền vượt giới hạn của VNPAY.")
    if provider == "ZALOPAY" and order.het_han_giu_hang_luc - now < timedelta(
        seconds=gateway.zalopay.MIN_LIFETIME + 1,
    ):
        raise Problem("payment_window_short", "Đơn còn quá ít thời gian giữ hàng để mở ZaloPay.", 409)
    return ThanhToan.objects.create(
        don_hang=order, phuong_thuc=method, nha_cung_cap=provider, so_tien=amount,
        khoa_chong_trung=key, tao_luc=now, het_han_luc=order.het_han_giu_hang_luc,
    ), True


def start(account, order_id, provider, key, client_ip="127.0.0.1"):
    payment, created = _allocate(account, order_id, provider, key)
    if not created:
        return payment, False
    # SQL commit trước khi gọi mạng. Nếu kết quả không rõ, giữ lại cùng requestId để tra cứu.
    try:
        if provider in gateway.DEMO_PROVIDERS:
            data = {"checkout_url": reverse("demo-payment", args=[payment.pk])}
        else:
            data = gateway.open_payment(payment, client_ip)
        state = "CHO_KET_QUA"
    except gateway.GatewayUnknown:
        data, state = {}, "DANG_DOI_SOAT"
    except Problem:
        apply_result(payment.pk, "THAT_BAI", None)
        raise
    with transaction.atomic():
        find(DonHang.objects.select_for_update(), pk=payment.don_hang_id)
        ThanhToan.objects.filter(pk=payment.pk, trang_thai="KHOI_TAO").update(
            trang_thai=state, du_lieu_dieu_huong=json.dumps(data),
        )
    payment.refresh_from_db()
    return payment, True


@transaction.atomic
def apply_result(payment_id, status, amount, transaction_id=None, *, cancelled=False):
    original = find(ThanhToan.objects, pk=payment_id)
    order = find(DonHang.objects.select_for_update(), pk=original.don_hang_id)
    payment = find(ThanhToan.objects, pk=payment_id)
    values = navigation(payment)
    if payment.trang_thai == "THANH_CONG" or values.get("thu_trung_cho_hoan"):
        return payment
    if payment.phuong_thuc == "COD":
        raise Problem("invalid_payment", "Chỉ xử lý kết quả từ cổng thanh toán trực tuyến.")
    if status == "THANH_CONG" and (amount != payment.so_tien or not transaction_id):
        status = "DANG_DOI_SOAT"
    if status == "THANH_CONG" and ThanhToan.objects.filter(
        nha_cung_cap=payment.nha_cung_cap, ma_giao_dich_doi_tac=transaction_id,
    ).exclude(pk=payment_id).exists():
        status = "DANG_DOI_SOAT"
    others = ThanhToan.objects.filter(don_hang=order, trang_thai__in=TRANG_THAI_DANG_THU).exclude(pk=payment_id)
    now = timezone.now()
    if status == "THANH_CONG":
        extra_charge = others.filter(trang_thai="THANH_CONG").exists()
        no_reservation = order.trang_thai_don_hang_id != "CHO_THANH_TOAN" or (
            order.het_han_giu_hang_luc is None or order.het_han_giu_hang_luc <= now
        )
        from .support import open_refund
        if extra_charge:
            # Ràng buộc 1 khoản thu thành công/đơn. Lưu tham chiếu giao dịch thừa để xử lý hoàn.
            values["thu_trung_cho_hoan"] = True
            updates = {"ma_giao_dich_doi_tac": transaction_id, "thanh_toan_luc": now,
                       "du_lieu_dieu_huong": json.dumps(values)}
            open_refund(order, f"Khoản thu trùng cần xử lý. Mã đối tác {transaction_id}.")
        else:
            others.update(trang_thai="THAT_BAI")
            updates = {"trang_thai": status, "ma_giao_dich_doi_tac": transaction_id, "thanh_toan_luc": now}
            if no_reservation:
                if order.trang_thai_don_hang_id == "CHO_THANH_TOAN":
                    orders.expire_one(order.pk)
                open_refund(order, f"Giao dịch thành công sau khi đơn đóng hoặc hết hạn. Mã đối tác {transaction_id}.")
            else:
                simulated = payment.nha_cung_cap in gateway.DEMO_PROVIDERS
                note = "Đã ghi nhận thanh toán mô phỏng" if simulated else "Đã xác minh thanh toán trực tuyến"
                orders.change_state(order, "CHO_XAC_NHAN", note=note)
                receipt = "Biên nhận thanh toán mô phỏng" if simulated else "Biên nhận thanh toán"
                notifications.after_commit(
                    f"{receipt} {order.ma_don_hang}",
                    f"Số tiền {payment.so_tien} VND. Mã giao dịch {transaction_id}.",
                    order.thong_tin_ca_nhan.tai_khoan.email,
                )
    elif payment.trang_thai in TERMINAL:
        return payment
    else:
        updates = {"trang_thai": status}
        if status == "THAT_BAI" and cancelled:
            values["khach_huy"] = True
            updates["du_lieu_dieu_huong"] = json.dumps(values)
    ThanhToan.objects.filter(pk=payment_id).update(**updates)
    payment.refresh_from_db()
    return payment


def receive_notice(provider, notice, reference):
    payment = find(ThanhToan.objects.exclude(ma_giao_dich_doi_tac__startswith=SEEDED_REFERENCE_PREFIX),
                   khoa_chong_trung=notice.key, nha_cung_cap=provider)
    if notice.reference != reference(payment):
        raise Problem("invalid_gateway_reference", "Mã giao dịch không khớp.", 409)
    result = notice.result
    if result.amount != payment.so_tien:
        raise Problem("invalid_gateway_amount", "Số tiền của cổng không khớp với đơn hàng.", 409)
    if result.status == "DANG_DOI_SOAT":
        return payment
    if result.status == "THANH_CONG" and not result.transaction_id:
        raise Problem("gateway_unconfirmed", "Cổng chưa trả mã giao dịch đã thu.", 409)
    # apply_result khóa đơn, kiểm tra giao dịch lặp và xử lý khoản thu sau khi hết hạn.
    updated = apply_result(payment.pk, result.status, result.amount, result.transaction_id, cancelled=result.cancelled)
    if result.status == "THANH_CONG" and updated.ma_giao_dich_doi_tac != result.transaction_id:
        if updated.trang_thai == "THANH_CONG":
            raise Problem("gateway_already_processed", "Giao dịch đã được ghi nhận với mã đối tác khác.", 409)
        raise Problem("gateway_unconfirmed", "Kết quả thanh toán cần đối soát.", 409)
    return updated


def momo_ipn(payload):
    gateway.verify_momo_ipn(payload)
    try:
        key = UUID(payload["requestId"])
    except (ValueError, TypeError, AttributeError) as exc:
        raise Problem("invalid_gateway_reference", "Mã giao dịch không hợp lệ.") from exc
    return receive_notice("MOMO", Notice(key, payload["orderId"], gateway.momo_result(payload)), gateway.reference)


def scoped(account):
    return ThanhToan.objects.filter(don_hang__thong_tin_ca_nhan__tai_khoan=account)


@transaction.atomic
def _remember_zalopay_return(payment_id):
    payment = find(ThanhToan.objects.select_for_update(), pk=payment_id)
    if payment.trang_thai == "CHO_KET_QUA":
        values = navigation(payment)
        if values.get("da_thoat_zalopay") is not True:
            values["da_thoat_zalopay"] = True
            payment.du_lieu_dieu_huong = json.dumps(values)
            payment.save(update_fields=["du_lieu_dieu_huong"])
    return payment


def reconcile(payment, *, zalo_return=None):
    if (payment.nha_cung_cap in gateway.DEMO_PROVIDERS or payment.trang_thai in TERMINAL
            or (payment.ma_giao_dich_doi_tac or "").startswith(SEEDED_REFERENCE_PREFIX)):
        return payment
    gateway.require_gateway(payment.nha_cung_cap)
    cancel_requested = payment.nha_cung_cap == "ZALOPAY" and (
        navigation(payment).get("da_thoat_zalopay") is True or gateway.zalopay.returned_unpaid(payment, zalo_return)
    )
    try:
        result = gateway.query_payment(payment)
        if result.status == "DANG_DOI_SOAT" and cancel_requested:
            # Chỉ mở cổng khác sau khi ZaloPay xác nhận phiên cũ đã đóng.
            if gateway.zalopay.cancel_payment(payment):
                return apply_result(payment.pk, "THAT_BAI", None, cancelled=True)
            return _remember_zalopay_return(payment.pk)
    except gateway.GatewayUnknown:
        if cancel_requested:
            return _remember_zalopay_return(payment.pk)
        payment.refresh_from_db()
        return payment
    if (result.status == "DANG_DOI_SOAT" or (result.amount is not None and result.amount != payment.so_tien)
            or (result.status == "THANH_CONG" and (result.amount is None or not result.transaction_id))):
        # Một truy vấn đang xử lý cũng có thể chạy đồng thời với webhook. Đọc lại trạng thái đã lưu.
        payment.refresh_from_db()
        return payment
    return apply_result(payment.pk, result.status, result.amount, result.transaction_id, cancelled=result.cancelled)


def review_queue():
    return ThanhToan.objects.filter(
        nha_cung_cap__in=gateway.configured_gateways(), trang_thai__in=("DANG_DOI_SOAT", "KHOI_TAO", "CHO_KET_QUA"),
    ).exclude(ma_giao_dich_doi_tac__startswith=SEEDED_REFERENCE_PREFIX).order_by("tao_luc", "pk")


def simulated_payment(account, payment_id):
    return find(scoped(account).filter(nha_cung_cap__in=gateway.simulated_providers()), pk=payment_id)


def demo_result(account, payment_id, outcome):
    payment = simulated_payment(account, payment_id)
    if payment.trang_thai in TERMINAL:
        return payment
    return apply_result(payment.pk, outcome, payment.so_tien, f"DEMO-{payment.khoa_chong_trung.hex}")

