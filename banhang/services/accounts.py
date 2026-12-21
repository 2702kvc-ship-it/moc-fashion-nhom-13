import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import OuterRef, Q, Subquery
from django.middleware.csrf import rotate_token
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from banhang.models import PhieuXacThuc, TaiKhoan, ThongTinCaNhan
from .errors import Problem, find

logger = logging.getLogger(__name__)
ROLES = ("KHACH_HANG", "NHAN_VIEN", "ADMIN", "QUAN_LY")
ACCOUNT_STATES = ("CHO_XAC_NHAN", "HOAT_DONG", "KHOA", "VO_HIEU")
OTP_PURPOSES = ("DANG_KY", "DAT_LAI_MAT_KHAU")
DUMMY_PASSWORD = make_password(secrets.token_urlsafe(32))
PROFILE_FIELDS = ("ho_ten", "ngay_sinh", "dia_chi", "anh_dai_dien_url")


def public_account(account):
    return {field: getattr(account, field) for field in (
        "tai_khoan_id", "email", "so_dien_thoai", "vai_tro", "trang_thai", "tao_luc",
    )}


def require_password(raw, confirmation):
    if raw != confirmation:
        raise Problem("password_mismatch", "Xác nhận mật khẩu không khớp.", field="xac_nhan_mat_khau")
    try:
        validate_password(raw)
    except ValidationError as exc:
        raise Problem("weak_password", "Mật khẩu chưa đáp ứng yêu cầu.", reasons=exc.messages) from exc
    if not any(character.isalpha() for character in raw) or not any(character.isdigit() for character in raw):
        raise Problem("weak_password", "Mật khẩu cần có cả chữ và số.")
    return raw


def check_unique(email, phone, exclude=None):
    accounts = TaiKhoan.objects.exclude(pk=exclude)
    if email and accounts.filter(email__iexact=email).exists():
        raise Problem("email_taken", "Email đã được sử dụng.", 409, field="email")
    if phone and accounts.filter(so_dien_thoai=phone).exists():
        raise Problem("phone_taken", "Số điện thoại đã được sử dụng.", 409, field="so_dien_thoai")


def session_stamp(account):
    source = f"{account.pk}:{account.mat_khau_bam}:{account.vai_tro}"
    return salted_hmac("mocfashion.session", source, algorithm="sha256").hexdigest()


def session_account(request):
    account_id = request.session.get("account_id")
    if account_id is None:
        return None
    account = TaiKhoan.objects.filter(pk=account_id, trang_thai="HOAT_DONG").first()
    if account and constant_time_compare(request.session.get("account_stamp", ""), session_stamp(account)):
        return account
    request.session.flush()
    return None


def start_session(request, account):
    request.session.cycle_key()
    request.session["account_id"] = account.pk
    request.session["account_stamp"] = session_stamp(account)
    rotate_token(request)


def hit_limit(scope, identity, maximum, seconds):
    digest = salted_hmac("mocfashion.rate", f"{scope}:{identity}", algorithm="sha256").hexdigest()
    key = f"limit:{digest}"
    cache.add(key, 0, timeout=seconds)
    try:
        attempts = cache.incr(key)
    except ValueError:
        # Cache key can expire between add and incr at the end of the time window.
        cache.add(key, 1, timeout=seconds)
        attempts = 1
    if attempts > maximum:
        raise Problem("rate_limited", "Thao tác quá nhiều lần. Vui lòng thử lại sau.", 429, retry_after=seconds)
    return key


def login(request, identity, password):
    source = request.META.get("REMOTE_ADDR", "")
    identity = identity.lower()
    if identity.startswith("+84") and len(identity) == 12:
        identity = "0" + identity[3:]
    hit_limit("login-source", source, 50, 60)
    key = hit_limit("login-account", identity, 5, 60)
    account = TaiKhoan.objects.filter(Q(email__iexact=identity) | Q(so_dien_thoai=identity)).first()
    if not check_password(password, account.mat_khau_bam if account else DUMMY_PASSWORD) or account is None:
        raise Problem("invalid_credentials", "Tài khoản hoặc mật khẩu không chính xác.", 401)
    if account.trang_thai == "CHO_XAC_NHAN":
        raise Problem("verification_required", "Tài khoản cần xác thực email.", 403, email=account.email)
    if account.trang_thai != "HOAT_DONG":
        raise Problem("account_unavailable", "Tài khoản bị khóa hoặc vô hiệu. Vui lòng liên hệ hỗ trợ.", 403)
    cache.delete(key)
    start_session(request, account)
    return account


def otp_hash(account, purpose, code):
    return salted_hmac("mocfashion.otp", f"{account.pk}:{purpose}:{code}", algorithm="sha256").digest()


@transaction.atomic
def create_account(email, phone, name, raw, *, role="KHACH_HANG", state="CHO_XAC_NHAN"):
    check_unique(email, phone)
    account = TaiKhoan.objects.create(
        email=email, so_dien_thoai=phone, mat_khau_bam=make_password(raw),
        vai_tro=role, trang_thai=state,
    )
    ThongTinCaNhan.objects.create(tai_khoan=account, ho_ten=name, loai_ho_so="CA_NHAN")
    return account


def send_otp(email, purpose):
    # Gửi thư sau khi commit. Nếu SMTP lỗi, phiếu vẫn có thể được cấp lại.
    with transaction.atomic():
        states = {"DANG_KY": "CHO_XAC_NHAN", "DAT_LAI_MAT_KHAU": "HOAT_DONG"}
        account = TaiKhoan.objects.select_for_update().filter(email__iexact=email, trang_thai=states[purpose]).first()
        if account is None:
            return False
        now = timezone.now()
        tickets = PhieuXacThuc.objects.filter(tai_khoan=account, muc_dich=purpose, dung_luc__isnull=True)
        if tickets.filter(tao_luc__gte=now - timedelta(seconds=60)).exists():
            return False
        tickets.update(dung_luc=now)
        code = f"{secrets.randbelow(1000000):06d}"
        ticket = PhieuXacThuc.objects.create(
            tai_khoan=account, muc_dich=purpose, otp_bam=otp_hash(account, purpose, code),
            tao_luc=now, het_han_luc=now + timedelta(minutes=5),
        )
    operation = "xác thực đăng ký" if purpose == "DANG_KY" else "đặt lại mật khẩu"
    try:
        if send_mail(
            f"Mộc Fashion · Mã {operation}",
            f"Mã {operation} của bạn là {code}. Mã có hiệu lực trong 5 phút.\n\n"
            "Hãy bỏ qua thư này nếu bạn không yêu cầu mã.",
            settings.DEFAULT_FROM_EMAIL, [account.email],
        ):
            return True
    except Exception:
        # Log dạng lỗi SMTP để debug. Không ghi OTP hoặc dữ liệu yêu cầu.
        logger.exception("OTP delivery failed for account id %s", account.pk)
    PhieuXacThuc.objects.filter(pk=ticket.pk, dung_luc__isnull=True).update(dung_luc=timezone.now())
    return False


def verify_otp(email, purpose, code, raw_password=None):
    failed = Problem("invalid_otp", "Mã xác thực sai, hết hạn hoặc hết số lần thử.")
    with transaction.atomic():
        state = "CHO_XAC_NHAN" if purpose == "DANG_KY" else "HOAT_DONG"
        account = TaiKhoan.objects.select_for_update().filter(email__iexact=email, trang_thai=state).first()
        ticket = None
        if account:
            ticket = PhieuXacThuc.objects.filter(
                tai_khoan=account, muc_dich=purpose, dung_luc__isnull=True,
            ).order_by("-pk").first()
        now = timezone.now()
        if ticket is None or ticket.het_han_luc <= now or ticket.so_lan_sai >= 5:
            raise failed
        correct = constant_time_compare(bytes(ticket.otp_bam), otp_hash(account, purpose, code))
        if correct:
            PhieuXacThuc.objects.filter(pk=ticket.pk).update(dung_luc=now)
            if purpose == "DANG_KY":
                TaiKhoan.objects.filter(pk=account.pk).update(trang_thai="HOAT_DONG")
            else:
                TaiKhoan.objects.filter(pk=account.pk).update(mat_khau_bam=make_password(raw_password))
        else:
            PhieuXacThuc.objects.filter(pk=ticket.pk).update(so_lan_sai=ticket.so_lan_sai + 1)
    # Thoát transaction trước khi báo mã sai để số lần đã thử được lưu.
    if not correct:
        raise failed


def active_profiles(account, kind):
    return ThongTinCaNhan.objects.filter(tai_khoan_id=account.pk, loai_ho_so=kind, ngung_su_dung_luc__isnull=True)


def active_profile_name(account_field):
    return Subquery(ThongTinCaNhan.objects.filter(
        tai_khoan_id=OuterRef(account_field), loai_ho_so="CA_NHAN", ngung_su_dung_luc__isnull=True,
    ).order_by("-pk").values("ho_ten")[:1])


@transaction.atomic
def update_profile(account, fields, profile_fields, current_password=None):
    current = find(TaiKhoan.objects.select_for_update(), pk=account.pk)
    if current_password is not None:
        verify_current_password(current, current_password)
    check_unique(fields.get("email"), fields.get("so_dien_thoai"), exclude=account.pk)
    if fields:
        TaiKhoan.objects.filter(pk=account.pk).update(**fields)
        current.refresh_from_db()
    if profile_fields:
        profiles = active_profiles(current, "CA_NHAN")
        old = profiles.first()
        initial = {field: getattr(old, field) for field in PROFILE_FIELDS} if old else {
            "ho_ten": current.email.split("@", 1)[0],
        }
        profiles.update(ngung_su_dung_luc=timezone.now())
        ThongTinCaNhan.objects.create(
            tai_khoan=current, loai_ho_so="CA_NHAN", **{**initial, **profile_fields},
        )
    return current


def create_address(account, fields, *, make_default):
    # Người gọi đã khóa tài khoản. Hồ sơ đã dùng trong đơn luôn có thể tra cứu.
    addresses = active_profiles(account, "GIAO_NHAN")
    default = make_default or not addresses.filter(la_mac_dinh=True).exists()
    if default:
        addresses.filter(la_mac_dinh=True).update(la_mac_dinh=False)
    return ThongTinCaNhan.objects.create(
        tai_khoan=account, loai_ho_so="GIAO_NHAN", la_mac_dinh=default, **fields,
    )


@transaction.atomic
def save_address(account, fields, *, address_id=None, make_default=False):
    find(TaiKhoan.objects.select_for_update(), pk=account.pk)
    if address_id is not None:
        addresses = active_profiles(account, "GIAO_NHAN")
        old = find(addresses, pk=address_id)
        addresses.filter(pk=address_id).update(ngung_su_dung_luc=timezone.now(), la_mac_dinh=False)
        make_default = make_default or old.la_mac_dinh
    return create_address(account, fields, make_default=make_default)


@transaction.atomic
def remove_address(account, address_id):
    find(TaiKhoan.objects.select_for_update(), pk=account.pk)
    addresses = active_profiles(account, "GIAO_NHAN")
    address = find(addresses, pk=address_id)
    addresses.filter(pk=address_id).update(ngung_su_dung_luc=timezone.now(), la_mac_dinh=False)
    if address.la_mac_dinh:
        replacement = addresses.order_by("pk").first()
        if replacement:
            addresses.filter(pk=replacement.pk).update(la_mac_dinh=True)


@transaction.atomic
def default_address(account, address_id):
    find(TaiKhoan.objects.select_for_update(), pk=account.pk)
    addresses = active_profiles(account, "GIAO_NHAN")
    address = find(addresses, pk=address_id)
    addresses.filter(la_mac_dinh=True).exclude(pk=address_id).update(la_mac_dinh=False)
    addresses.filter(pk=address_id).update(la_mac_dinh=True)
    address.la_mac_dinh = True
    return address


@transaction.atomic
def change_password(account, old, new):
    current = find(TaiKhoan.objects.select_for_update(), pk=account.pk)
    verify_current_password(current, old)
    current.mat_khau_bam = make_password(new)
    current.save(update_fields=["mat_khau_bam"])
    return current


def verify_current_password(account, password):
    if not check_password(password, account.mat_khau_bam):
        raise Problem("invalid_password", "Mật khẩu hiện tại không đúng.")


@transaction.atomic
def admin_update(actor, account_id, fields, profile_fields):
    target = find(TaiKhoan.objects.select_for_update(), pk=account_id)
    if target.pk == actor.pk and (
        fields.get("trang_thai", target.trang_thai) != "HOAT_DONG"
        or fields.get("vai_tro", target.vai_tro) != "ADMIN"
    ):
        raise Problem("self_admin", "Không thể khóa, vô hiệu hoặc hạ quyền tài khoản của chính mình.", 409)
    if "mat_khau" in fields:
        fields["mat_khau_bam"] = make_password(fields.pop("mat_khau"))
    return update_profile(target, fields, profile_fields)

