"""ZaloPay Gateway v2 create, callback and active reconciliation."""

import json

from django.conf import settings
from django.urls import reverse
from django.utils import timezone

from ..errors import Problem
from .common import (
    FAILED, PAID, PENDING, VIETNAM, GatewayUnknown, Notice, as_int, callback_url, checkout_url, local_demo_origin,
    parse_reference, post_json, result, return_url, signed, valid_signature,
)

BASE_URL = "https://sb-openapi.zalopay.vn/v2"
CREATE_FIELDS = ("app_id", "app_trans_id", "app_user", "amount", "app_time", "embed_data", "item")
RETURN_FIELDS = ("appid", "apptransid", "pmcid", "bankcode", "amount", "discountamount", "status")
REFERENCE_PATTERN = r"[0-9]{6}_(?P<key>[a-f0-9]{32})"
MIN_LIFETIME = 300


def reference(payment):
    date = payment.tao_luc.astimezone(VIETNAM).strftime("%y%m%d")
    return f"{date}_{payment.khoa_chong_trung.hex}"


def open_payment(payment, _client_ip):
    cfg = settings.MOC_ZALOPAY
    now = timezone.now()
    values = {
        "app_id": int(cfg["app_id"]), "app_trans_id": reference(payment), "app_time": int(now.timestamp() * 1000),
        "app_user": "MocFashionDemo" if local_demo_origin() else f"MOC-{payment.don_hang.thong_tin_ca_nhan_id}",
        "amount": int(payment.so_tien),
        "item": "[]", "embed_data": json.dumps({"redirecturl": f"{return_url(payment)}&payment_id={payment.pk}"}),
        "description": f"Moc Fashion - {payment.don_hang.ma_don_hang}", "bank_code": "",
        "callback_url": callback_url(reverse("zalopay-callback")),
        "expire_duration_seconds": min(2592000, int((payment.het_han_luc - now).total_seconds())),
    }
    if values["expire_duration_seconds"] < MIN_LIFETIME:
        # Lượt giữ hàng vừa hết thời gian tối thiểu. Web chưa gửi yêu cầu tới ZaloPay.
        raise Problem("payment_window_short", "Đơn còn quá ít thời gian giữ hàng để mở ZaloPay.", 409)
    values["mac"] = signed(cfg["key1"], "|".join(str(values[name]) for name in CREATE_FIELDS)).hex()
    response = post_json(f"{BASE_URL}/create", values)
    if as_int(response.get("return_code")) != 1:
        raise GatewayUnknown
    try:
        return {"checkout_url": checkout_url(response.get("order_url"), ("zalopay.vn", "zalopay.com.vn"))}
    except GatewayUnknown as exc:
        if isinstance(response.get("qr_code"), str) and response["qr_code"].startswith("000201"):
            raise Problem("hosted_checkout_unavailable", "Tài khoản ZaloPay cần bật cổng thanh toán chuyển hướng.", 409) from exc
        raise


def verify_callback(payload):
    cfg = settings.MOC_ZALOPAY
    raw = payload.get("data")
    if (not isinstance(raw, str)
            or not valid_signature(signed(cfg["key2"], raw).hex(), payload.get("mac"))):
        raise Problem("bad_signature", "Chữ ký ZaloPay không hợp lệ.", 403)
    try:
        values = json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise Problem("invalid_gateway_message", "Dữ liệu ZaloPay không hợp lệ.") from exc
    if (not isinstance(values, dict) or as_int(payload.get("type")) != 1
            or as_int(values.get("app_id")) != int(cfg["app_id"])):
        raise Problem("invalid_gateway_merchant", "Sai app hoặc loại thông báo ZaloPay.", 403)
    ref = values.get("app_trans_id")
    return Notice(parse_reference(ref, REFERENCE_PATTERN), ref,
                  result(PAID, values.get("amount"), values.get("zp_trans_id")))


def returned_unpaid(payment, payload):
    # -49 describes the browser return. The order may still be payable at the gateway.
    cfg = settings.MOC_ZALOPAY
    if not cfg["key2"] or not isinstance(payload, dict) or payload.get("status") != "-49":
        return False
    fields = [payload.get(name) for name in RETURN_FIELDS]
    if not all(isinstance(value, str) and len(value) <= 128 for value in fields):
        return False
    if (as_int(payload["appid"]) != as_int(cfg["app_id"]) or payload["apptransid"] != reference(payment)
            or as_int(payload["amount"]) != payment.so_tien):
        return False
    return valid_signature(signed(cfg["key2"], "|".join(fields)).hex(), payload.get("checksum"))


def _order_request(action, payment):
    cfg = settings.MOC_ZALOPAY
    values = {"app_id": int(cfg["app_id"]), "app_trans_id": reference(payment)}
    data = f"{values['app_id']}|{values['app_trans_id']}|{cfg['key1']}"
    values["mac"] = signed(cfg["key1"], data).hex()
    return post_json(f"{BASE_URL}/{action}", values)


def cancel_payment(payment):
    return as_int(_order_request("cancel", payment).get("return_code")) == 1


def query_payment(payment):
    payload = _order_request("query", payment)
    code = as_int(payload.get("return_code"))
    if code == 1 and payload.get("is_processing") is False:
        return result(PAID, payload.get("amount"), payload.get("zp_trans_id"))
    if code == 4 and payload.get("is_processing") is False:
        return result(FAILED, None, None, cancelled=True)
    # 'Không tìm thấy' và 'chưa thanh toán' không chứng minh giao dịch đã thất bại.
    if code == 2 and as_int(payload.get("sub_return_code")) == -54 and timezone.now() >= payment.het_han_luc:
        return result(FAILED, None, None)
    return result(PENDING, None, None)

