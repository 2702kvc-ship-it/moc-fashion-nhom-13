"""VNPAY 2.1.0 redirect, server notification and QueryDR."""

from ipaddress import ip_address
from urllib.parse import urlencode
from uuid import uuid4

from django.conf import settings
from django.utils import timezone

from ..errors import Problem
from .common import (
    FAILED, PAID, PENDING, VIETNAM, GatewayUnknown, Notice, parse_reference,
    post_json, result, return_url, signed, valid_signature,
)

PAY_URL = "https://sandbox.vnpayment.vn/paymentv2/vpcpay.html"
QUERY_URL = "https://sandbox.vnpayment.vn/merchant_webapi/api/transaction"
QUERY_REQUEST_FIELDS = (
    "vnp_RequestId", "vnp_Version", "vnp_Command", "vnp_TmnCode", "vnp_TxnRef", "vnp_TransactionDate",
    "vnp_CreateDate", "vnp_IpAddr", "vnp_OrderInfo",
)
QUERY_RESPONSE_FIELDS = (
    "vnp_ResponseId", "vnp_Command", "vnp_ResponseCode", "vnp_Message", "vnp_TmnCode", "vnp_TxnRef",
    "vnp_Amount", "vnp_BankCode", "vnp_PayDate", "vnp_TransactionNo", "vnp_TransactionType",
    "vnp_TransactionStatus", "vnp_OrderInfo", "vnp_PromotionCode", "vnp_PromotionAmount",
)
REFERENCE_PATTERN = r"MOC(?P<key>[a-f0-9]{32})"


def reference(payment):
    return f"MOC{payment.khoa_chong_trung.hex}"


def _timestamp(value):
    return value.astimezone(VIETNAM).strftime("%Y%m%d%H%M%S")


def _sign(data):
    return signed(settings.MOC_VNPAY["hash_secret"], data, "sha512").hex()


def _ordered_query(values):
    return urlencode(sorted(values.items()))


def _description(payment):
    return f"Thanh toan don hang {payment.don_hang.ma_don_hang}"


def _pipe_values(values, fields):
    return "|".join("" if values.get(key) is None else str(values[key]) for key in fields)


def open_payment(payment, client_ip):
    try:
        client_ip = str(ip_address(client_ip))
    except ValueError:
        client_ip = "127.0.0.1"
    values = {
        "vnp_Version": "2.1.0", "vnp_Command": "pay", "vnp_TmnCode": settings.MOC_VNPAY["tmn_code"],
        "vnp_Amount": int(payment.so_tien * 100), "vnp_CurrCode": "VND", "vnp_TxnRef": reference(payment),
        "vnp_OrderInfo": _description(payment), "vnp_OrderType": "200000", "vnp_Locale": "vn",
        "vnp_ReturnUrl": return_url(payment), "vnp_IpAddr": client_ip,
        "vnp_CreateDate": _timestamp(payment.tao_luc), "vnp_ExpireDate": _timestamp(payment.het_han_luc),
    }
    query = _ordered_query(values)
    return {"checkout_url": f"{PAY_URL}?{query}&vnp_SecureHash={_sign(query)}"}


def _result(payload, *, query=False):
    response, state = payload.get("vnp_ResponseCode"), payload.get("vnp_TransactionStatus")
    if response == "00" and state == "00":
        status = PAID
    elif (query and response == "00" and state == "02") or (not query and state == "02" and response != "00"):
        status = FAILED
    else:
        status = PENDING
    return result(status, payload.get("vnp_Amount"), payload.get("vnp_TransactionNo"), scale=100)


def verify_ipn(params):
    fields = {name: values for name, values in params.lists() if name.startswith("vnp_")}
    if any(len(values) != 1 for values in fields.values()):
        raise Problem("bad_signature", "Tham số thông báo bị lặp.", 403)
    payload = {name: values[0] for name, values in fields.items()}
    signature = payload.pop("vnp_SecureHash", None)
    payload.pop("vnp_SecureHashType", None)
    if not valid_signature(_sign(_ordered_query(payload)), signature):
        raise Problem("bad_signature", "Chữ ký VNPAY không hợp lệ.", 403)
    if payload.get("vnp_TmnCode") != settings.MOC_VNPAY["tmn_code"]:
        raise Problem("invalid_gateway_merchant", "Sai mã merchant VNPAY.", 403)
    ref = payload.get("vnp_TxnRef")
    return Notice(parse_reference(ref, REFERENCE_PATTERN), ref, _result(payload))


def query_payment(payment):
    values = {
        "vnp_RequestId": uuid4().hex, "vnp_Version": "2.1.0", "vnp_Command": "querydr",
        "vnp_TmnCode": settings.MOC_VNPAY["tmn_code"], "vnp_TxnRef": reference(payment),
        "vnp_TransactionDate": _timestamp(payment.tao_luc), "vnp_CreateDate": _timestamp(timezone.now()),
        "vnp_IpAddr": settings.MOC_VNPAY_QUERY_IP, "vnp_OrderInfo": _description(payment),
    }
    values["vnp_SecureHash"] = _sign(_pipe_values(values, QUERY_REQUEST_FIELDS))
    payload = post_json(QUERY_URL, values)
    if (payload.get("vnp_TmnCode") != values["vnp_TmnCode"] or payload.get("vnp_TxnRef") != values["vnp_TxnRef"]
            or payload.get("vnp_Command") != "querydr"
            or not valid_signature(_sign(_pipe_values(payload, QUERY_RESPONSE_FIELDS)), payload.get("vnp_SecureHash"))):
        raise GatewayUnknown
    return _result(payload, query=True)

