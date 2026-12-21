from django.db.models import Q
from django.db.models.functions import Coalesce

from banhang.models import YeuCauHoTro
from banhang.services import accounts, reviews, support
from banhang.services.errors import Problem, find
from . import serializers
from .http import CUSTOMER, MANAGER, STAFF, endpoint, page
from .input import Data


@endpoint(("POST",))
def contact(request):
    account, data = request.account, request.data
    if account and account.vai_tro != "KHACH_HANG":
        raise Problem("forbidden", "Tài khoản nội bộ không gửi yêu cầu khách hàng.", 403)
    email = data.email("email_lien_he", default=None)
    phone = data.phone("so_dien_thoai_lien_he", default=None)
    accounts.hit_limit("support-source", request.META.get("REMOTE_ADDR", ""), 15, 3600)
    accounts.hit_limit("support-person", account.pk if account else (email or phone), 5, 600)
    ticket = support.create_ticket(
        account, kind=data.choice("loai", support.KINDS, default="TU_VAN"), subject=data.text("chu_de", 200),
        message=data.text("noi_dung", 10000), name=data.text("ho_ten", 150, default=None), email=email, phone=phone,
        order_id=data.integer("don_hang_id", default=None), product_id=data.integer("bien_the_san_pham_id", default=None),
    )
    return {**serializers.ticket(ticket), "du_kien_phan_hoi_gio": 24}, 201


def _ticket_list(query, params):
    for key, options in (("trang_thai", support.STATES), ("loai", support.KINDS)):
        if params.has(key):
            query = query.filter(**{key: params.choice(key, options)})
    if params.has("q"):
        name = params.text("q", 150)
        query = query.alias(ten_lien_he=Coalesce(
            accounts.active_profile_name("thong_tin_ca_nhan__tai_khoan_id"), "thong_tin_ca_nhan__ho_ten",
        )).filter(Q(chu_de__icontains=name) | Q(noi_dung__icontains=name) | Q(ten_lien_he__icontains=name))
    selected, meta = page(query.order_by("-gui_luc", "-pk"), params)
    return {"items": [serializers.ticket(item) for item in selected], **meta}


@endpoint(("GET",), CUSTOMER)
def my_tickets(request):
    return _ticket_list(support.own_tickets(request.account), Data(request.GET))


@endpoint(("GET",), CUSTOMER)
def my_ticket(request, ticket_id):
    return serializers.ticket(find(support.own_tickets(request.account), pk=ticket_id), detail=True)


@endpoint(("POST",), CUSTOMER)
def my_reply(request, ticket_id):
    item = support.add_reply(request.account, ticket_id, request.data.text("noi_dung", 10000))
    return serializers.reply(item), 201


@endpoint(("GET",), STAFF)
def tickets(request):
    return _ticket_list(YeuCauHoTro.objects.all(), Data(request.GET))


@endpoint(("GET", "PATCH"), STAFF)
def ticket(request, ticket_id):
    if request.method == "GET":
        item = find(YeuCauHoTro.objects, pk=ticket_id)
    else:
        data = request.data
        item = support.update_ticket(request.account, ticket_id, data.choice("trang_thai", (*support.STATES, None),
                                                                           default=None),
                                     data.integer("nguoi_xu_ly_id", default=None))
    return serializers.ticket(item, detail=True)


@endpoint(("POST",), STAFF)
def reply(request, ticket_id):
    item = support.add_reply(request.account, ticket_id, request.data.text("noi_dung", 10000), internal=True)
    return serializers.reply(item), 201


@endpoint(("POST",), STAFF)
def retry(request, ticket_id, reply_id):
    return serializers.reply(support.retry_reply(ticket_id, reply_id))


def _feedback_tickets():
    return YeuCauHoTro.objects.filter(Q(loai__in=("GOP_Y", "KHIEU_NAI")) | Q(trang_thai="CHUYEN_CAP_TREN"))


@endpoint(("GET",), MANAGER)
def feedback(request):
    params = Data(request.GET)
    kind = params.choice("loai_phan_hoi", ("danh-gia", "ho-tro"), default="danh-gia")
    if kind == "ho-tro":
        return _ticket_list(_feedback_tickets(), params)
    query = reviews.listing()
    if params.has("so_sao"):
        query = query.filter(so_sao=params.integer("so_sao", maximum=5))
    if params.has("q"):
        term = params.text("q", 150)
        query = query.filter(Q(noi_dung__icontains=term) | Q(ten_ho_so__icontains=term))
    if params.has("san_pham_id"):
        query = query.filter(chi_tiet_don_hang__bien_the_san_pham__san_pham_id=params.integer("san_pham_id"))
    rating = reviews.rating(query.filter(trang_thai="HIEN_THI"))
    selected, meta = page(query, params)
    return {"items": [serializers.review(item, author=True) for item in selected], **rating, **meta}


@endpoint(("GET",), MANAGER)
def feedback_item(request, kind, item_id):
    if kind == "danh-gia":
        return serializers.review(find(reviews.listing(), pk=item_id), author=True)
    if kind == "ho-tro":
        return serializers.ticket(find(_feedback_tickets(), pk=item_id), detail=True)
    raise Problem("not_found", "Không tìm thấy phản hồi.", 404)

