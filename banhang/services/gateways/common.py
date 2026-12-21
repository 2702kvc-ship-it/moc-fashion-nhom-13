import hmac
import json
import re
from dataclasses import dataclass
from decimal import Decimal
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import UUID
from zoneinfo import ZoneInfo

from django.conf import settings

from ..errors import Problem

VIETNAM = ZoneInfo("Asia/Ho_Chi_Minh")
PENDING, PAID, FAILED = "DANG_DOI_SOAT", "THANH_CONG", "THAT_BAI"


class GatewayUnknown(Exception):
    """The gateway may have received the request. Reconcile the same payment."""


@dataclass(frozen=True)
class Result:
    status: str = PENDING
    amount: Decimal | None = None
    transaction_id: str | None = None
    cancelled: bool = False


@dataclass(frozen=True)
class Notice:
    key: UUID
    reference: str
    result: Result


def as_int(value):
    # Gateway JSON may represent integer fields as strings. Never round an amount.
    if type(value) is int:
        return value
    if isinstance(value, str) and re.fullmatch(r"-?[0-9]{1,19}", value):
        return int(value)
    return None


def result(status, amount, transaction_id, *, scale=1, cancelled=False):
    units, identifier = as_int(amount), as_int(transaction_id)
    return Result(status, Decimal(units) / scale if units is not None and units > 0 else None,
                  str(identifier) if identifier is not None and identifier > 0 else None, cancelled)


def parse_reference(value, pattern, details=None):
    match = re.fullmatch(pattern, value) if isinstance(value, str) else None
    if not match:
        raise Problem("invalid_gateway_reference", "Mã giao dịch không hợp lệ.", **(details or {}))
    return UUID(hex=match["key"])


def signed(secret, data, digest="sha256"):
    return hmac.digest(secret.encode(), data.encode() if isinstance(data, str) else data, digest)


def valid_signature(expected, provided):
    return isinstance(provided, str) and provided.isascii() and hmac.compare_digest(expected, provided)


def public_origin():
    origin = settings.MOC_PAYMENT_PUBLIC_ORIGIN.rstrip("/")
    try:
        parsed = urlsplit(origin)
        if (parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password
                and not parsed.path and not parsed.query and not parsed.fragment and parsed.port in (443, None)):
            return origin
    except ValueError:
        pass
    return ""


def local_demo_origin():
    # Khóa demo dùng chung chỉ kích hoạt trên máy phát triển với host loopback.
    if not settings.DEBUG or settings.MOC_PAYMENT_PUBLIC_ORIGIN:
        return ""
    if set(settings.ALLOWED_HOSTS) - {"localhost", "127.0.0.1", "[::1]"}:
        return ""
    origin = settings.MOC_PAYMENT_LOCAL_DEMO_ORIGIN
    match = re.fullmatch(r"http://127\.0\.0\.1:([0-9]{1,5})", origin)
    return origin if match and 0 < int(match[1]) <= 65535 else ""


def callback_url(path):
    # Tên miền dành riêng cho ví dụ. Demo cục bộ nhận kết quả qua API tra cứu.
    origin = public_origin() or ("https://mocfashion.example" if local_demo_origin() else "")
    return origin + path if origin else ""


def return_url(payment):
    origin = public_origin() or local_demo_origin()
    return f"{origin}/payment/{payment.don_hang_id}/?gateway_return=1"


def checkout_url(value, allowed_domains=()):
    # Cho phép URL HTTPS từ phản hồi trực tiếp của cổng. ShopeePay dùng nhiều tên miền chuyển hướng.
    try:
        parsed = urlsplit(value) if isinstance(value, str) and not re.search(r"[\s\\]", value) else None
        if (parsed and parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password
                and (not allowed_domains or any(
                    parsed.hostname == host or parsed.hostname.endswith("." + host) for host in allowed_domains
                ))):
            return value
    except ValueError:
        pass
    raise GatewayUnknown


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def post_json(url, values, *, headers=None):
    body = json.dumps(values, ensure_ascii=False, separators=(",", ":")).encode()
    request = Request(url, body, {
        "Content-Type": "application/json", "Accept": "application/json",
        **(headers(body) if headers else {}),
    }, method="POST")
    try:
        # Không theo redirect của API vì request chứa chữ ký của merchant.
        with build_opener(NoRedirect).open(request, timeout=12) as response:
            raw = response.read(64 * 1024 + 1)
        if len(raw) <= 64 * 1024:
            payload = json.loads(raw)
            if isinstance(payload, dict):
                return payload
    except (OSError, ValueError, RecursionError):
        pass
    raise GatewayUnknown

