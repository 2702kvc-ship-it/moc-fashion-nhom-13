from django.db import transaction
from django.db.models import BinaryField, Case, OuterRef, Subquery, Value, When
from django.db.models.expressions import RawSQL
from django.urls import reverse
from django.utils import timezone

from banhang.models import HoiThoai, TinNhan
from .accounts import active_profile_name
from .errors import Problem, find

CUSTOMER = "KHACH_HANG"


def scoped(actor):
    rooms = HoiThoai.objects.all()
    return rooms.filter(khach_hang=actor) if actor.vai_tro == CUSTOMER else rooms


def inbox(actor):
    latest = TinNhan.objects.filter(hoi_thoai_id=OuterRef("pk")).order_by("-pk")
    return scoped(actor).select_related("khach_hang").annotate(
        ten_khach=active_profile_name("khach_hang_id"),
        tin_cuoi=Subquery(latest.values("noi_dung")[:1]),
    ).order_by("-cap_nhat_luc", "-pk")


def room_data(room, actor):
    return {
        "hoi_thoai_id": room.pk,
        "tieu_de": "Mộc Fashion" if actor.vai_tro == CUSTOMER else (room.ten_khach or "Khách hàng"),
        "email_khach": room.khach_hang.email if actor.vai_tro != CUSTOMER else None,
        "tin_cuoi": (room.tin_cuoi or "Hình ảnh")[:100],
        "cap_nhat_luc": room.cap_nhat_luc,
    }


def message_query():
    # Trang tin nhắn chỉ lấy siêu dữ liệu. Ảnh được tải qua đường dẫn có kiểm tra quyền riêng.
    return TinNhan.objects.select_related("nguoi_gui").defer("anh").annotate(
        co_anh=Case(When(anh__isnull=False, then=Value(True)), default=Value(False)),
        ten_nguoi_gui=active_profile_name("nguoi_gui_id"),
    )


def message_data(message, actor):
    mine = message.nguoi_gui_id == actor.pk
    title = message.ten_nguoi_gui or "Khách hàng"
    if actor.vai_tro == CUSTOMER and not mine:
        title = "Mộc Fashion"
    return {
        "tin_nhan_id": message.pk,
        "hoi_thoai_id": message.hoi_thoai_id,
        "cua_toi": mine,
        "nguoi_gui": title,
        "noi_dung": message.noi_dung,
        "anh_url": reverse("chat-image", args=[message.pk]) if message.co_anh else None,
        "gui_luc": message.gui_luc,
    }


def messages(actor, room_id, *, after, before, limit):
    room = find(scoped(actor), pk=room_id)
    query = message_query().filter(hoi_thoai=room)
    if after is not None:
        rows = list(query.filter(pk__gt=after).order_by("pk")[: limit + 1])
        return rows[:limit], len(rows) > limit
    if before is not None:
        query = query.filter(pk__lt=before)
    rows = list(query.order_by("-pk")[: limit + 1])
    return list(reversed(rows[:limit])), len(rows) > limit


@transaction.atomic
def send(actor, room_id, text, image):
    if not text and not image:
        raise Problem("empty_chat_message", "Hãy nhập tin nhắn hoặc đính kèm ảnh.")
    if room_id is None:
        if actor.vai_tro != CUSTOMER:
            raise Problem("missing_chat_room", "Hãy chọn khách hàng để trả lời.")
        room, _ = HoiThoai.objects.get_or_create(khach_hang=actor)
        room_id = room.pk
    # Cùng một hội thoại ghi tuần tự để polling theo mã tin nhắn đọc đủ các tin đã commit.
    room = find(scoped(actor).select_for_update(), pk=room_id)
    sent_at = timezone.now()
    # SQL Server cần kiểu varbinary rõ ràng cho ảnh NULL trong INSERT.
    attachment = image if image is not None else RawSQL("CAST(NULL AS varbinary(max))", (), output_field=BinaryField())
    message = TinNhan.objects.create(
        hoi_thoai=room, nguoi_gui=actor, noi_dung=text, anh=attachment, gui_luc=sent_at,
    )
    HoiThoai.objects.filter(pk=room.pk).update(cap_nhat_luc=sent_at)
    return message_query().get(pk=message.pk)


def private_image(actor, message_id):
    message = find(
        TinNhan.objects.filter(hoi_thoai__in=scoped(actor), anh__isnull=False).only("anh"), pk=message_id,
    )
    return bytes(message.anh)
