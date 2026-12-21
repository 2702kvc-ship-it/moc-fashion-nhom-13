from uuid import uuid4

from django.conf import settings
from django.urls import reverse

from .errors import Problem
from .gateways import shopeepay, vnpay, zalopay
from .gateways.common import (
    FAILED, PAID, PENDING, GatewayUnknown, as_int, callback_url, checkout_url, local_demo_origin, post_json,
    public_origin, result, signed, valid_signature,
)

DEMO_PROVIDERS = {"DEMO_QR": "VI_DIEN_TU", "DEMO_WALLET": "VI_DIEN_TU", "DEMO_CARD": "THE"}
MOMO_FIELDS = (
    "amount", "extraData", "message", "orderId", "orderInfo", "orderType", "partnerCode",
    "payType", "requestId", "responseTime", "resultCode", "transId",
)
MOMO_DECLINED = {98, 1001, 1002, 1003, 1004, 1005, 1006, 1007, 1017, 1026, 2019, 4001, 4002, 4100}
SANDBOXES = {"VNPAY": vnpay, "ZALOPAY": zalopay, "SHOPEEPAY": shopeepay}


def simulated_providers():
    selected = settings.MOC_DEMO_PAYMENT_PROVIDERS
    if selected:
        return {code: method for code, method in DEMO_PROVIDERS.items() if code in selected}
    return DEMO_PROVIDERS if settings.MOC_DEMO_PAYMENTS else {}


def available():
    providers = {}
    origin = public_origin()
    demo_origin = local_demo_origin()
    cfg = settings.MOC_MOMO
    if all(cfg.get(name) for name in ("partner_code", "access_key", "secret_key")) and (
        origin or demo_origin or (cfg.get("redirect_url") and cfg.get("ipn_url"))
    ):
        providers["MOMO"] = "VI_DIEN_TU"
    if origin and all(settings.MOC_VNPAY.values()):
        providers["VNPAY"] = "THE"
    zalo = settings.MOC_ZALOPAY
    if ((origin or demo_origin) and (as_int(zalo["app_id"]) or 0) > 0 and zalo["key1"]
            and (demo_origin or settings.MOC_PAYMENT_QUERY_ONLY or zalo["key2"])):
        providers["ZALOPAY"] = "VI_DIEN_TU"
    if origin and all(settings.MOC_SHOPEEPAY.values()):
        providers["SHOPEEPAY"] = "VI_DIEN_TU"
    providers.update(simulated_providers())
    return providers


def configured_gateways():
    return available().keys() - DEMO_PROVIDERS.keys()


def hosted_checkout_enabled(provider):
    # App demo 553 của ZaloPay trả dữ liệu QR, kể cả khi yêu cầu phương thức ví.
    return not (provider == "ZALOPAY" and as_int(settings.MOC_ZALOPAY["app_id"]) == 553)


def require_gateway(provider):
    if provider not in configured_gateways():
        raise Problem("provider_unavailable", "Cổng thanh toán chưa được cấu hình.", 404)


def require_callback(provider):
    require_gateway(provider)
    # Demo dùng chung khóa sandbox. Lấy trạng thái từ API của cổng trước khi ghi nhận thanh toán.
    if settings.MOC_PAYMENT_QUERY_ONLY or local_demo_origin():
        raise Problem("demo_query_only", "Sandbox này ghi nhận kết quả qua API đối soát.", 403)


def open_payment(payment, client_ip):
    provider = payment.nha_cung_cap
    if provider == "MOMO":
        return open_momo(payment)
    return SANDBOXES[provider].open_payment(payment, client_ip)


def query_payment(payment):
    provider = payment.nha_cung_cap
    if provider == "MOMO":
        return momo_result(check_momo(payment))
    return SANDBOXES[provider].query_payment(payment)


def reference(payment):
    return f"MOC-{payment.khoa_chong_trung.hex}"


def _sign(values, fields):
    config = settings.MOC_MOMO
    try:
        plaintext = "&".join(
            [f"accessKey={config['access_key']}"] + [f"{field}={values[field]}" for field in fields]
        )
    except KeyError as exc:
        raise Problem("invalid_gateway_message", "Kết quả thanh toán thiếu trường bắt buộc.") from exc
    return signed(config["secret_key"], plaintext).hex()


def _post(action, values):
    return post_json(f"https://test-payment.momo.vn/v2/gateway/api/{action}", values)


def open_momo(payment):
    cfg = settings.MOC_MOMO
    ipn = callback_url(reverse("momo-ipn"))
    origin = public_origin() or local_demo_origin()
    # Bỏ qua query của trình duyệt khi quay về. Backend đối soát bằng đúng giao dịch đã tạo.
    return_path = reverse("momo-return", args=[payment.don_hang_id, payment.pk]) if origin else ""
    values = {
        "amount": int(payment.so_tien), "extraData": "",
        "ipnUrl": ipn or cfg["ipn_url"],
        "orderId": reference(payment), "partnerCode": cfg["partner_code"],
        "orderInfo": f"Mo thanh toan {payment.don_hang.ma_don_hang}",
        "redirectUrl": origin + return_path if origin else cfg["redirect_url"], "requestId": str(payment.khoa_chong_trung),
        "requestType": "captureWallet", "lang": "vi", "autoCapture": True,
    }
    values["signature"] = _sign(values, (
        "amount", "extraData", "ipnUrl", "orderId", "orderInfo", "partnerCode",
        "redirectUrl", "requestId", "requestType",
    ))
    result = _post("create", values)
    if (result.get("orderId") != values["orderId"] or result.get("requestId") != values["requestId"]
            or result.get("partnerCode") != cfg["partner_code"]):
        raise GatewayUnknown
    if as_int(result.get("resultCode")) != 0:
        raise GatewayUnknown
    return {"checkout_url": checkout_url(result.get("payUrl"), ("momo.vn",))}


def check_momo(payment):
    cfg = settings.MOC_MOMO
    values = {"orderId": reference(payment), "partnerCode": cfg["partner_code"],
              "requestId": str(uuid4()), "lang": "vi"}
    values["signature"] = _sign(values, ("orderId", "partnerCode", "requestId"))
    result = _post("query", values)
    if (result.get("orderId") != values["orderId"] or result.get("partnerCode") != cfg["partner_code"]
            or result.get("requestId") != values["requestId"]):
        raise GatewayUnknown
    return result


def verify_momo_ipn(payload):
    require_callback("MOMO")
    if (any(type(payload.get(key)) not in (str, int) for key in MOMO_FIELDS)
            or payload.get("partnerCode") != settings.MOC_MOMO["partner_code"]
            or not valid_signature(_sign(payload, MOMO_FIELDS), payload.get("signature"))):
        raise Problem("bad_signature", "Chữ ký thanh toán không hợp lệ.", 403)


def momo_result(payload):
    code = as_int(payload.get("resultCode"))
    status = PAID if code == 0 else (FAILED if code in MOMO_DECLINED else PENDING)
    return result(status, payload.get("amount"), payload.get("transId"), cancelled=code == 1006)

