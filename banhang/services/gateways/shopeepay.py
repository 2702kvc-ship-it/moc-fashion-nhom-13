"""Vietnam Checkout with ShopeePay (wallet v3)."""

import base64
from uuid import uuid4

from django.conf import settings

from ..errors import Problem
from .common import (
    FAILED, PAID, PENDING, GatewayUnknown, Notice, as_int, checkout_url, parse_reference,
    post_json, result, return_url, signed, valid_signature,
)

BASE_URL = "https://api.uat.wallet.airpay.vn/v3/merchant-host"
PAYMENT_TYPE = 13
REFERENCE_PATTERN = r"MOC-(?P<key>[a-f0-9]{32})"


def reference(payment):
    return f"MOC-{payment.khoa_chong_trung.hex}"


def _merchant():
    cfg = settings.MOC_SHOPEEPAY
    return {"merchant_ext_id": cfg["merchant_ext_id"], "store_ext_id": cfg["store_ext_id"]}


def _signature(raw):
    return base64.b64encode(signed(settings.MOC_SHOPEEPAY["secret_key"], raw)).decode("ascii")


def _headers(raw):
    return {"X-Airpay-ClientId": settings.MOC_SHOPEEPAY["client_id"], "X-Airpay-Req-H": _signature(raw)}


def _call(action, values):
    response = post_json(f"{BASE_URL}/{action}", values, headers=_headers)
    if response.get("request_id") != values["request_id"] or as_int(response.get("errcode")) != 0:
        raise GatewayUnknown
    return response


def open_payment(payment, _client_ip):
    response = _call("order/create", {
        **_merchant(), "request_id": str(payment.khoa_chong_trung), "payment_reference_id": reference(payment),
        "amount": int(payment.so_tien * 100), "currency": "VND", "return_url": return_url(payment),
        "platform_type": "mweb", "expiry_time": int(payment.het_han_luc.timestamp()),
    })
    return {"checkout_url": checkout_url(response.get("redirect_url_http"))}


def _result(payload, state):
    if state == 3:
        status = PAID
    elif state in (4, 6, 7) and payload.get("transaction_sn"):
        status = FAILED
    else:
        status = PENDING
    return result(status, payload.get("amount"), payload.get("transaction_sn"), scale=100)


def verify_callback(payload, raw, signature):
    if not valid_signature(_signature(raw), signature):
        raise Problem("bad_signature", "Chữ ký ShopeePay không hợp lệ.", 403)
    if any(payload.get(name) != value for name, value in _merchant().items()):
        raise Problem("invalid_gateway_merchant", "Sai merchant hoặc cửa hàng ShopeePay.", 403)
    state = as_int(payload.get("transaction_status"))
    # Một số thông báo Checkout dùng bộ tên trường cũ.
    if "transaction_type" not in payload and "payment_status" in payload:
        ref = payload.get("payment_reference_id")
        state = 3 if as_int(payload.get("payment_status")) == 1 else None
    else:
        if as_int(payload.get("transaction_type")) != PAYMENT_TYPE:
            raise Problem("invalid_gateway_message", "Thông báo không phải giao dịch thanh toán ShopeePay.")
        ref = payload.get("reference_id") or payload.get("payment_reference_id")
    return Notice(parse_reference(ref, REFERENCE_PATTERN), ref, _result(payload, state))


def query_payment(payment):
    response = _call("transaction/check", {
        **_merchant(), "request_id": uuid4().hex, "reference_id": reference(payment),
        "transaction_type": PAYMENT_TYPE, "amount": int(payment.so_tien * 100),
    })
    item = response.get("transaction")
    if (not isinstance(item, dict) or item.get("reference_id") != reference(payment)
            or as_int(item.get("transaction_type")) != PAYMENT_TYPE
            or any(item.get(name) != value for name, value in _merchant().items())):
        raise GatewayUnknown
    return _result(item, as_int(item.get("status")))

