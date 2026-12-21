from datetime import timedelta
import re

from django.conf import settings
from django.db import transaction
from django.db.models import Avg, Count, FloatField, Prefetch
from django.db.models.functions import Cast
from django.utils import timezone

from banhang.models import AnhDanhGia, ChiTietDonHang, DanhGia
from . import orders
from .accounts import active_profile_name
from .errors import Problem, find


def listing():
    return DanhGia.objects.select_related(
        "chi_tiet_don_hang__bien_the_san_pham__san_pham", "chi_tiet_don_hang__don_hang",
    ).annotate(
        ten_ho_so=active_profile_name("chi_tiet_don_hang__don_hang__thong_tin_ca_nhan__tai_khoan_id"),
    ).prefetch_related(
        Prefetch("anhdanhgia_set", queryset=AnhDanhGia.objects.order_by("thu_tu")),
    ).order_by("-tao_luc", "-pk")


def public_for(product_id):
    return listing().filter(chi_tiet_don_hang__bien_the_san_pham__san_pham_id=product_id, trang_thai="HIEN_THI")


def eligible_purchases(actor, product_id):
    query = ChiTietDonHang.objects.filter(
        don_hang__in=orders.scoped(actor).filter(trang_thai_don_hang_id="HOAN_THANH"),
        bien_the_san_pham__san_pham_id=product_id, danhgia__isnull=True,
    ).select_related("don_hang", "bien_the_san_pham").order_by("-don_hang__dat_luc", "-pk")
    return [
        {"don_hang_id": line.don_hang_id, "chi_tiet_don_hang_id": line.pk, "ma_don_hang": line.don_hang.ma_don_hang,
         "mau_sac": line.bien_the_san_pham.mau_sac, "kich_co": line.bien_the_san_pham.kich_co}
        for line in query
    ]


def rating(query):
    scores = query.aggregate(diem_trung_binh=Avg(Cast("so_sao", FloatField())), so_luot=Count("pk"))
    return {
        "diem_trung_binh": round(scores["diem_trung_binh"] or 0, 2),
        "so_luot": scores["so_luot"],
    }


def edit_window_open(review, now):
    return now <= review.tao_luc + timedelta(days=settings.MOC_REVIEW_EDIT_DAYS)


@transaction.atomic
def save_review(actor, order_id, line_id, fields, images, action):
    content = fields.get("noi_dung", "").casefold()
    if any(re.search(rf"\b{re.escape(term)}\b", content) for term in settings.MOC_REVIEW_BLOCKED_TERMS):
        raise Problem("review_content_rejected", "Nội dung đánh giá chứa từ không phù hợp.", field="noi_dung")
    order = orders.owned_locked(actor, order_id)
    if order.trang_thai_don_hang_id != "HOAN_THANH":
        raise Problem("review_ineligible", "Chỉ đánh giá sản phẩm của đơn đã hoàn thành.", 409)
    line = find(ChiTietDonHang.objects, pk=line_id, don_hang=order)
    review = DanhGia.objects.filter(chi_tiet_don_hang=line).first()
    if action == "POST":
        if review is not None:
            raise Problem("review_exists", "Sản phẩm trong đơn này đã được đánh giá.", 409)
        review = DanhGia.objects.create(chi_tiet_don_hang=line, **fields)
    else:
        if review is None or review.trang_thai != "HIEN_THI":
            raise Problem("not_found", "Không tìm thấy đánh giá.", 404)
        now = timezone.now()
        if not edit_window_open(review, now):
            raise Problem("review_window_closed", "Đã hết thời hạn thay đổi đánh giá.", 409)
        if action == "DELETE":
            DanhGia.objects.filter(pk=review.pk).update(trang_thai="DA_AN", cap_nhat_luc=now)
            return listing().get(pk=review.pk)
        DanhGia.objects.filter(pk=review.pk).update(**fields, cap_nhat_luc=now)
    if images is not None:
        AnhDanhGia.objects.filter(danh_gia=review).delete()
        AnhDanhGia.objects.bulk_create([AnhDanhGia(danh_gia=review, **image) for image in images])
    return listing().get(pk=review.pk)

