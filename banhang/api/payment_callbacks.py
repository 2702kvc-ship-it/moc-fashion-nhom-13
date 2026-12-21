"""Translate verified gateway notifications into the acknowledgement each sandbox expects."""

from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from banhang.services import payment_gateways, payments
from banhang.services.errors import Problem
from banhang.services.gateways import shopeepay, vnpay, zalopay
from .http import endpoint

VNPAY_ERRORS = {
    "bad_signature": ("97", "Invalid signature"),
    "invalid_gateway_merchant": ("97", "Invalid merchant"),
    "not_found": ("01", "Order not found"),
    "invalid_gateway_reference": ("01", "Order not found"),
    "invalid_gateway_amount": ("04", "Invalid amount"),
    "gateway_already_processed": ("02", "Order already confirmed"),
}


@csrf_exempt
@endpoint(("POST",))
def momo_ipn(request):
    payments.momo_ipn(request.data.values)
    return HttpResponse(status=204)


@endpoint(("GET",))
def vnpay_ipn(request):
    payment_gateways.require_gateway("VNPAY")
    try:
        notice = vnpay.verify_ipn(request.GET)
        payments.receive_notice("VNPAY", notice, vnpay.reference)
    except Problem as exc:
        code, message = VNPAY_ERRORS.get(exc.code, ("99", "Unconfirmed transaction"))
    else:
        code, message = "00", "Confirm success"
    return JsonResponse({"RspCode": code, "Message": message})


@csrf_exempt
@endpoint(("POST",))
def zalopay_callback(request):
    payment_gateways.require_callback("ZALOPAY")
    try:
        notice = zalopay.verify_callback(request.data.values)
        payments.receive_notice("ZALOPAY", notice, zalopay.reference)
    except Problem as exc:
        code = -1 if exc.code in ("bad_signature", "invalid_gateway_merchant") else 0
        return JsonResponse({"return_code": code, "return_message": "Unconfirmed transaction"})
    return JsonResponse({"return_code": 1, "return_message": "success"})


@csrf_exempt
@endpoint(("POST",))
def shopeepay_callback(request):
    payment_gateways.require_gateway("SHOPEEPAY")
    try:
        notice = shopeepay.verify_callback(
            request.data.values, request.body, request.headers.get("X-Airpay-Req-H"),
        )
        payments.receive_notice("SHOPEEPAY", notice, shopeepay.reference)
    except Problem:
        return JsonResponse({"errcode": 1, "debug_msg": "Unconfirmed transaction"})
    return JsonResponse({"errcode": 0, "debug_msg": "success"})

