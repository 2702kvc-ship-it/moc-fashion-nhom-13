import json
import logging
from functools import wraps

from django.core.exceptions import RequestDataTooBig
from django.db import IntegrityError
from django.http import JsonResponse
from django.middleware.csrf import get_token

from banhang.services import accounts
from banhang.services.errors import Problem
from .input import Data

logger = logging.getLogger(__name__)

CUSTOMER = ("KHACH_HANG",)
STAFF = ("NHAN_VIEN", "ADMIN")
ADMIN = ("ADMIN",)
MANAGER = ("QUAN_LY",)


def error_response(exc):
    response = JsonResponse(
        {"error": {"code": exc.code, "message": exc.message, **exc.details}},
        status=exc.status,
    )
    response["Cache-Control"] = "no-store"
    if "retry_after" in exc.details:
        response["Retry-After"] = str(exc.details["retry_after"])
    return response


def csrf_failure(request, reason=""):
    return error_response(Problem("csrf_failed", "Phiên xác thực yêu cầu đã hết hạn.", 403))


def endpoint(methods, roles=(), *, multipart=False):
    def decorate(view):
        @wraps(view)
        def handler(request, **params):
            try:
                if request.method not in methods:
                    response = error_response(Problem("method_not_allowed", "Phương thức không hỗ trợ.", 405))
                    response["Allow"] = ", ".join(methods)
                    return response
                request.account = accounts.session_account(request)
                if roles and request.account is None:
                    raise Problem("login_required", "Bạn cần đăng nhập.", 401)
                if roles and request.account.vai_tro not in roles:
                    raise Problem("forbidden", "Tài khoản không có quyền thực hiện.", 403)
                body = {}
                if multipart and request.content_type != "multipart/form-data":
                    raise Problem("invalid_content_type", "Gửi ảnh qua multipart/form-data.", 415)
                if not multipart and request.method in ("POST", "PUT", "PATCH") and request.body:
                    if request.content_type != "application/json":
                        raise Problem("invalid_content_type", "Gửi dữ liệu JSON.", 415)
                    try:
                        body = json.loads(request.body)
                    except (ValueError, UnicodeError, RecursionError) as exc:
                        raise Problem("invalid_json", "JSON không hợp lệ.") from exc
                request.data = Data(body)
                result = view(request, **params)
                if isinstance(result, tuple):
                    result, status = result
                else:
                    status = 200
                if hasattr(result, "status_code"):
                    response = result
                else:
                    response = JsonResponse({"data": result}, status=status)
                response["Cache-Control"] = "no-store"
                return response
            except Problem as exc:
                return error_response(exc)
            except RequestDataTooBig:
                return error_response(Problem("body_too_large", "Dữ liệu vượt kích thước cho phép.", 413))
            except IntegrityError:
                logger.exception("SQL Server rejected an API write")
                return error_response(Problem("data_conflict", "Dữ liệu bị trùng hoặc đã thay đổi.", 409))
        return handler
    return decorate


@endpoint(("GET",))
def csrf(request):
    return {"csrf_token": get_token(request)}


def page(query, params):
    limit = params.integer("limit", default=24, minimum=1, maximum=100)
    offset = params.integer("offset", default=0, minimum=0, maximum=1000000)
    return query[offset:offset + limit], {"total": query.count(), "limit": limit, "offset": offset}

