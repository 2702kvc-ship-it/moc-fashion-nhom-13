from django.http import HttpResponse

from banhang.services import chat
from banhang.services.accounts import hit_limit
from banhang.services.errors import Problem
from banhang.services.images import check_upload_length, jpeg_bytes
from .http import CUSTOMER, MANAGER, STAFF, endpoint, page
from .input import Data

CHAT_ROLES = (*CUSTOMER, *STAFF, *MANAGER)


@endpoint(("GET",), CHAT_ROLES)
def inbox(request):
    selected, meta = page(chat.inbox(request.account), Data(request.GET))
    return {"items": [chat.room_data(room, request.account) for room in selected], **meta}


@endpoint(("GET",), CHAT_ROLES)
def messages(request, room_id):
    params = Data(request.GET)
    after = params.integer("after", default=None)
    before = params.integer("before", default=None)
    if after is not None and before is not None:
        raise Problem("invalid_chat_cursor", "Chỉ dùng một mốc tin nhắn.")
    rows, more = chat.messages(
        request.account, room_id, after=after, before=before,
        limit=params.integer("limit", default=40, maximum=60),
    )
    return {"items": [chat.message_data(row, request.account) for row in rows], "con_tin": more}


@endpoint(("POST",), CHAT_ROLES, multipart=True)
def send(request):
    hit_limit("chat-send", request.account.pk, 45, 60)
    check_upload_length(request.META.get("CONTENT_LENGTH", ""))
    data = Data(request.POST)
    room_id = data.integer("hoi_thoai_id", default=None)
    text = data.text("noi_dung", 2000, default="", allow_blank=True)
    images = request.FILES.getlist("anh")
    if len(images) > 1:
        raise Problem("too_many_chat_images", "Mỗi tin nhắn đính kèm một ảnh.")
    image = jpeg_bytes(images[0], max_side=1400) if images else None
    message = chat.send(request.account, room_id, text, image)
    return chat.message_data(message, request.account), 201


@endpoint(("GET",), CHAT_ROLES)
def image(request, message_id):
    response = HttpResponse(chat.private_image(request.account, message_id), content_type="image/jpeg")
    response["Content-Disposition"] = 'inline; filename="anh-tin-nhan.jpg"'
    return response
