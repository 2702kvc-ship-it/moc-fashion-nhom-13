import re

from django.db.models import Q
from django.middleware.csrf import rotate_token
from django.utils import timezone

from banhang.models import TaiKhoan
from banhang.services import accounts
from banhang.services.errors import Problem, find
from . import serializers
from .http import ADMIN, CUSTOMER, endpoint, page
from .input import Data


def password(data):
    return accounts.require_password(data.text("mat_khau", 128, strip=False),
                                     data.text("xac_nhan_mat_khau", 128, strip=False))


def contact_fields(data):
    return {
        "ho_ten": data.text("ho_ten", 150), "dia_chi": data.text("dia_chi", 500),
        "so_dien_thoai_lien_he": data.phone("so_dien_thoai_lien_he"),
        "email_lien_he": data.email("email_lien_he", default=None),
    }


@endpoint(("POST",))
def register(request):
    if request.account:
        raise Problem("already_authenticated", "Hãy đăng xuất trước khi đăng ký.", 409)
    data = request.data
    accounts.hit_limit("register", request.META.get("REMOTE_ADDR", ""), 8, 3600)
    account = accounts.create_account(data.email("email"), data.phone("so_dien_thoai"),
                                      data.text("ho_ten", 150), password(data))
    delivered = accounts.send_otp(account.email, "DANG_KY")
    return {"email": account.email, "trang_thai": account.trang_thai, "otp_da_gui": delivered}, 201


@endpoint(("POST",))
def request_otp(request):
    data = request.data
    email = data.email("email")
    accounts.hit_limit("otp-send-source", request.META.get("REMOTE_ADDR", ""), 20, 600)
    accounts.hit_limit("otp-send-email", email, 5, 600)
    accounts.send_otp(email, data.choice("muc_dich", accounts.OTP_PURPOSES))
    return {"da_tiep_nhan": True}, 202


@endpoint(("POST",))
def verify(request):
    data = request.data
    email = data.email("email")
    purpose = data.choice("muc_dich", accounts.OTP_PURPOSES, default="DANG_KY")
    otp = data.text("otp", 6)
    if not re.fullmatch(r"[0-9]{6}", otp):
        data.invalid("otp")
    accounts.hit_limit("otp-verify-source", request.META.get("REMOTE_ADDR", ""), 60, 600)
    accounts.verify_otp(email, purpose, otp, password(data) if purpose == "DAT_LAI_MAT_KHAU" else None)
    return {"thanh_cong": True}


@endpoint(("POST",))
def login(request):
    data = request.data
    account = accounts.login(request, data.text("dinh_danh", 254), data.text("mat_khau", 128, strip=False))
    destinations = {"QUAN_LY": "/manage/reports/", "NHAN_VIEN": "/manage/orders/", "ADMIN": "/manage/products/"}
    return {"account": accounts.public_account(account), "redirect": destinations.get(account.vai_tro, "/account/")}


@endpoint(("POST",))
def logout(request):
    request.session.flush()
    rotate_token(request)
    return {"thanh_cong": True}


@endpoint(("GET",))
def session(request):
    if not request.account:
        return None
    active = accounts.active_profiles(request.account, "CA_NHAN").first()
    return {
        **accounts.public_account(request.account),
        "ho_so": serializers.fields(active, "ho_ten", "dia_chi", "anh_dai_dien_url") if active else None,
    }


def _login_fields(data):
    return {
        **({"email": data.email("email")} if data.has("email") else {}),
        **({"so_dien_thoai": data.phone("so_dien_thoai")} if data.has("so_dien_thoai") else {}),
    }


@endpoint(("GET", "PATCH"), CUSTOMER)
def me(request):
    account = request.account
    data = request.data
    if request.method == "PATCH":
        profile_fields = {}
        if data.has("ho_ten"):
            profile_fields["ho_ten"] = data.text("ho_ten", 150)
        if data.has("ngay_sinh"):
            birth = data.date("ngay_sinh", default=None)
            if birth and birth > timezone.localdate():
                data.invalid("ngay_sinh")
            profile_fields["ngay_sinh"] = birth
        if data.has("anh_dai_dien_url"):
            profile_fields["anh_dai_dien_url"] = data.url("anh_dai_dien_url", default=None, static=True)
        if data.has("dia_chi"):
            profile_fields["dia_chi"] = data.text("dia_chi", 500, default=None)
        fields = _login_fields(data)
        raw = data.text("mat_khau_hien_tai", 128, strip=False) if fields else None
        if fields:
            if fields.get("email") not in (None, account.email):
                # Email mới phải được xác thực trước khi có thể đăng nhập hay đặt lại mật khẩu.
                account = accounts.update_profile(account, {**fields, "trang_thai": "CHO_XAC_NHAN"}, profile_fields, raw)
                request.session.flush()
                delivered = accounts.send_otp(account.email, "DANG_KY")
                return {"account": accounts.public_account(account), "can_xac_thuc_email": True, "otp_da_gui": delivered}
        account = accounts.update_profile(account, fields, profile_fields, raw)
    profile = accounts.active_profiles(account, "CA_NHAN").first()
    return {"account": accounts.public_account(account), "ho_so": serializers.profile(profile)}


@endpoint(("POST",), CUSTOMER)
def change_password(request):
    data = request.data
    account = accounts.change_password(request.account, data.text("mat_khau_hien_tai", 128, strip=False), password(data))
    accounts.start_session(request, account)
    return {"thanh_cong": True}


@endpoint(("GET", "POST"), CUSTOMER)
def addresses(request):
    account, data = request.account, request.data
    if request.method == "POST":
        address = accounts.save_address(account, contact_fields(data), make_default=data.boolean("la_mac_dinh", default=False))
        return serializers.profile(address), 201
    return [serializers.profile(address) for address in accounts.active_profiles(account, "GIAO_NHAN")
            .order_by("-la_mac_dinh", "-pk")]


@endpoint(("GET", "PUT", "DELETE"), CUSTOMER)
def address(request, address_id):
    account, data = request.account, request.data
    if request.method == "DELETE":
        accounts.remove_address(account, address_id)
        return {"thanh_cong": True}
    if request.method == "PUT":
        item = accounts.save_address(account, contact_fields(data), address_id=address_id,
                                     make_default=data.boolean("la_mac_dinh", default=False))
    else:
        item = find(accounts.active_profiles(account, "GIAO_NHAN"), pk=address_id)
    return serializers.profile(item)


@endpoint(("POST",), CUSTOMER)
def make_default(request, address_id):
    return serializers.profile(accounts.default_address(request.account, address_id))


@endpoint(("GET", "POST"), ADMIN)
def admin_accounts(request):
    data = request.data
    if request.method == "POST":
        account = accounts.create_account(
            data.email("email"), data.phone("so_dien_thoai"), data.text("ho_ten", 150), password(data),
            role=data.choice("vai_tro", accounts.ROLES), state="HOAT_DONG",
        )
        return accounts.public_account(account), 201
    params = Data(request.GET)
    query = TaiKhoan.objects.order_by("-pk")
    if params.has("q"):
        keyword = params.text("q", 150)
        query = query.filter(Q(email__icontains=keyword) | Q(so_dien_thoai__icontains=keyword))
    for key, choices in (("vai_tro", accounts.ROLES), ("trang_thai", accounts.ACCOUNT_STATES)):
        if params.has(key):
            query = query.filter(**{key: params.choice(key, choices)})
    selected, meta = page(query, params)
    return {"items": [accounts.public_account(account) for account in selected], **meta}


@endpoint(("GET", "PATCH", "DELETE"), ADMIN)
def admin_account(request, account_id):
    data = request.data
    if request.method in ("PATCH", "DELETE"):
        changes = _login_fields(data) if request.method == "PATCH" else {"trang_thai": "VO_HIEU"}
        if request.method == "PATCH":
            if data.has("vai_tro"):
                changes["vai_tro"] = data.choice("vai_tro", accounts.ROLES)
            if data.has("trang_thai"):
                changes["trang_thai"] = data.choice("trang_thai", accounts.ACCOUNT_STATES)
            if data.has("mat_khau"):
                changes["mat_khau"] = password(data)
        personal = {"ho_ten": data.text("ho_ten", 150)} if request.method == "PATCH" and data.has("ho_ten") else {}
        account = accounts.admin_update(request.account, account_id, changes, personal)
    else:
        account = find(TaiKhoan.objects, pk=account_id)
    return {"account": accounts.public_account(account),
            "ho_so": serializers.profile(accounts.active_profiles(account, "CA_NHAN").first())}

