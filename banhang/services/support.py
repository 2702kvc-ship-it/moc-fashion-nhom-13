from django.conf import settings
from django.db import transaction

from banhang.models import TaiKhoan, ThongTinCaNhan, TraoDoiHoTro, YeuCauHoTro
from . import accounts, catalog, notifications, orders
from .errors import Problem, find

STATES = ("CHO_XU_LY", "DANG_XU_LY", "DA_XU_LY", "CHUYEN_CAP_TREN")
KINDS = ("TU_VAN", "KHIEU_NAI", "GOP_Y", "HOAN_TIEN")
TRANSITIONS = {
    "CHO_XU_LY": {"DANG_XU_LY", "CHUYEN_CAP_TREN"},
    "DANG_XU_LY": {"DA_XU_LY", "CHUYEN_CAP_TREN"},
    "CHUYEN_CAP_TREN": {"DANG_XU_LY", "DA_XU_LY"},
    "DA_XU_LY": {"DANG_XU_LY"},
}


def own_tickets(account):
    return YeuCauHoTro.objects.filter(thong_tin_ca_nhan__tai_khoan=account)


@transaction.atomic
def create_ticket(account, *, kind, subject, message, name, email, phone, order_id, product_id):
    order = find(orders.scoped(account), pk=order_id) if order_id and account else None
    if (order_id and not account) or (kind == "HOAN_TIEN" and order is None):
        raise Problem("order_required", "Bạn cần đăng nhập và chọn đơn hàng của mình.", 401 if not account else 400)
    if product_id and order:
        find(orders.order_lines(order), bien_the_san_pham_id=product_id)
    elif product_id:
        find(catalog.public_variants(), pk=product_id)
    if account:
        profile = accounts.active_profiles(account, "CA_NHAN").first()
        name = name or (profile.ho_ten if profile else account.email.split("@", 1)[0])
        email, phone = account.email, account.so_dien_thoai
    if not name or not (email or phone):
        raise Problem("contact_required", "Cần họ tên và ít nhất một kênh liên hệ.")
    profile = ThongTinCaNhan.objects.create(
        tai_khoan=account, loai_ho_so="HO_TRO", ho_ten=name, email_lien_he=email, so_dien_thoai_lien_he=phone,
    )
    ticket = YeuCauHoTro.objects.create(
        thong_tin_ca_nhan=profile, loai=kind, chu_de=subject, noi_dung=message,
        don_hang=order, bien_the_san_pham_id=product_id,
    )
    notifications.after_commit("Mộc Fashion đã tiếp nhận yêu cầu",
                               f"Mã yêu cầu #{ticket.pk}. Dự kiến phản hồi trong 24 giờ.", email)
    if settings.MOC_SUPPORT_INBOX:
        notifications.after_commit("Yêu cầu hỗ trợ mới", f"Yêu cầu #{ticket.pk} đang chờ xử lý.", settings.MOC_SUPPORT_INBOX)
    return ticket


def open_refund(order, message):
    # Ghi yêu cầu nghiệp vụ từ giao dịch. Nhân viên đối chiếu khoản thu trước khi hoàn.
    shipping = order.thong_tin_ca_nhan
    existing = YeuCauHoTro.objects.filter(don_hang=order, loai="HOAN_TIEN", noi_dung=message).first()
    if existing:
        return existing
    profile = ThongTinCaNhan.objects.create(
        tai_khoan_id=shipping.tai_khoan_id, loai_ho_so="HO_TRO", ho_ten=shipping.ho_ten,
        email_lien_he=shipping.tai_khoan.email, so_dien_thoai_lien_he=shipping.so_dien_thoai_lien_he,
    )
    return YeuCauHoTro.objects.create(
        thong_tin_ca_nhan=profile, don_hang=order, loai="HOAN_TIEN", chu_de="Đối chiếu hoàn tiền", noi_dung=message,
        trang_thai="CHUYEN_CAP_TREN",
    )


@transaction.atomic
def update_ticket(actor, ticket_id, target, assignee):
    ticket = find(YeuCauHoTro.objects.select_for_update(), pk=ticket_id)
    if target and target != ticket.trang_thai and target not in TRANSITIONS[ticket.trang_thai]:
        raise Problem("invalid_ticket_state", "Trạng thái xử lý yêu cầu không phù hợp.", 409)
    if assignee:
        find(TaiKhoan.objects, pk=assignee, vai_tro__in=("NHAN_VIEN", "ADMIN", "QUAN_LY"), trang_thai="HOAT_DONG")
    ticket.trang_thai = target or ticket.trang_thai
    ticket.nguoi_xu_ly_id = assignee or ticket.nguoi_xu_ly_id or actor.pk
    ticket.save(update_fields=["trang_thai", "nguoi_xu_ly"])
    return ticket


def _deliver_reply(reply_id, ticket):
    profile = ticket.thong_tin_ca_nhan
    account = profile.tai_khoan
    # Với tài khoản, gửi tới email hiện tại đã xác thực. Khách vãng lai dùng địa chỉ trên yêu cầu.
    email = profile.email_lien_he if account is None else (account.email if account.trang_thai == "HOAT_DONG" else None)
    success = notifications.send(f"Phản hồi yêu cầu Mộc Fashion #{ticket.pk}",
                                 TraoDoiHoTro.objects.get(pk=reply_id).noi_dung, email)
    # Với tài khoản đã đăng nhập, trao đổi luôn có thể đọc qua lịch sử yêu cầu.
    state = "DA_GUI" if success or (not email and account) else "THAT_BAI"
    TraoDoiHoTro.objects.filter(pk=reply_id, trang_thai_gui="CHO_GUI").update(trang_thai_gui=state)


def add_reply(actor, ticket_id, message, *, internal=False):
    with transaction.atomic():
        ticket = find(YeuCauHoTro.objects.select_for_update(), pk=ticket_id)
        if not internal and ticket.thong_tin_ca_nhan.tai_khoan_id != actor.pk:
            raise Problem("not_found", "Không tìm thấy yêu cầu.", 404)
        if not internal and ticket.trang_thai == "DA_XU_LY":
            ticket.trang_thai = "DANG_XU_LY"
            ticket.save(update_fields=["trang_thai"])
        if internal and ticket.trang_thai == "CHO_XU_LY":
            ticket.trang_thai = "DANG_XU_LY"
            ticket.nguoi_xu_ly_id = ticket.nguoi_xu_ly_id or actor.pk
            ticket.save(update_fields=["trang_thai", "nguoi_xu_ly"])
        reply = TraoDoiHoTro.objects.create(
            yeu_cau_ho_tro=ticket, noi_dung=message, tai_khoan=actor,
            ben_gui="NOI_BO_GUI" if internal else "KHACH_GUI",
            trang_thai_gui="CHO_GUI" if internal else "DA_GUI",
        )
        if internal:
            notifications.publish(
                ticket.thong_tin_ca_nhan.tai_khoan_id, "Mộc Fashion đã phản hồi", ticket.chu_de,
                f"/account/support/{ticket.pk}/",
            )
            transaction.on_commit(lambda: _deliver_reply(reply.pk, ticket), robust=True)
    reply.refresh_from_db()
    return reply


def retry_reply(ticket_id, reply_id):
    with transaction.atomic():
        ticket = find(YeuCauHoTro.objects.select_for_update(), pk=ticket_id)
        reply = find(TraoDoiHoTro.objects, pk=reply_id, yeu_cau_ho_tro=ticket, ben_gui="NOI_BO_GUI")
        if reply.trang_thai_gui != "THAT_BAI":
            raise Problem("reply_not_failed", "Chỉ gửi lại phản hồi đã gửi thất bại.", 409)
        TraoDoiHoTro.objects.filter(pk=reply_id).update(trang_thai_gui="CHO_GUI")
        transaction.on_commit(lambda: _deliver_reply(reply_id, ticket), robust=True)
    reply.refresh_from_db()
    return reply

