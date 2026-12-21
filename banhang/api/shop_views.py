from io import BytesIO
from uuid import UUID

import qrcode
from django.db.models import Count, Exists, F, OuterRef
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from banhang.models import BienTheSanPham, DanhMuc, KhuyenMai
from banhang.services import accounts, cart, catalog, inventory, orders, payment_gateways, payments, reviews
from banhang.services.errors import Problem, find
from . import serializers
from .account_views import contact_fields
from .http import CUSTOMER, endpoint, page
from .input import Data

SORTS = {"moi": ("-tao_luc", "-pk"), "gia_tang": ("gia_thap_nhat", "pk"), "gia_giam": ("-gia_thap_nhat", "pk")}


@endpoint(("GET",))
def categories(request):
    return list(DanhMuc.objects.filter(dang_hoat_dong=True).order_by("ten_danh_muc", "pk").values(
        "danh_muc_id", "ten_danh_muc", "mo_ta",
    ))


def product_balance(items):
    return inventory.balances(variant.pk for product in items for variant in product.bien_the.all())


def catalog_filters(params):
    variants = catalog.public_variants()
    low = params.money("gia_min", default=None)
    high = params.money("gia_max", default=None)
    if low is not None and high is not None and low > high:
        raise Problem("invalid_price_range", "Khoảng giá không hợp lệ.")
    if low is not None:
        variants = variants.filter(gia_ban__gte=low)
    if high is not None:
        variants = variants.filter(gia_ban__lte=high)
    color = params.text("mau_sac", 80, default=None)
    size = params.text("kich_co", 30, default=None)
    if color:
        variants = variants.filter(mau_sac__iexact=color)
    if size:
        variants = variants.filter(kich_co__iexact=size)
    return variants


@endpoint(("GET",))
def products(request):
    params = Data(request.GET)
    variants = catalog_filters(params)
    query = catalog.search(catalog.public_products(variants), params.text("q", 120, default=None))
    if params.has("danh_muc_id"):
        query = query.filter(danh_muc_id=params.integer("danh_muc_id"))
    if params.has("thuong_hieu"):
        query = query.filter(thuong_hieu__iexact=params.text("thuong_hieu", 100))
    query = query.order_by(*SORTS[params.choice("sort", tuple(SORTS), default="moi")])
    selected, meta = page(catalog.with_variants(query, variants), params)
    items = list(selected)
    balances = product_balance(items)
    return {"items": [catalog.serialize_product(item, balances) for item in items], **meta}


@endpoint(("GET",))
def product(request, product_id):
    item = find(catalog.with_variants(catalog.public_products(), catalog.public_variants()), pk=product_id)
    result = catalog.serialize_product(item, product_balance([item]), detail=True)
    if not result["bien_the"]:
        raise Problem("not_found", "Mẫu sản phẩm hiện chưa có biến thể đang bán.", 404)
    result.update(reviews.rating(reviews.public_for(product_id)))
    return result


@endpoint(("GET",))
def legacy_variant(request, variant_id):
    variant = find(BienTheSanPham.objects, pk=variant_id)
    return {"san_pham_id": variant.san_pham_id}


@endpoint(("GET",))
def product_reviews(request, product_id):
    find(catalog.public_products(), pk=product_id)
    query = reviews.public_for(product_id)
    customer = request.account if request.account and request.account.vai_tro in CUSTOMER else None
    if customer:
        query = query.annotate(
            chu_danh_gia_id=F("chi_tiet_don_hang__don_hang__thong_tin_ca_nhan__tai_khoan_id"),
        )
    selected, meta = page(query, Data(request.GET))
    now = timezone.now()
    items = []
    for item in selected:
        review = serializers.review(item)
        # Chỉ công khai tên gọi hiện tại của người đánh giá.
        review.pop("chi_tiet_don_hang_id")
        name = (item.ten_ho_so or "").split()
        review["nguoi_gui"] = name[-1] if name else "Khách hàng"
        order = item.chi_tiet_don_hang.don_hang
        if (customer and item.chu_danh_gia_id == customer.pk and order.trang_thai_don_hang_id == "HOAN_THANH"
                and reviews.edit_window_open(item, now)):
            review["quan_ly_danh_gia"] = {"don_hang_id": order.pk, "chi_tiet_don_hang_id": item.chi_tiet_don_hang_id}
        items.append(review)
    return {"items": items, "co_the_danh_gia": reviews.eligible_purchases(customer, product_id) if customer else [], **meta}


@endpoint(("GET",))
def promotions(request):
    now = timezone.now()
    query = KhuyenMai.objects.filter(
        trang_thai="KICH_HOAT", bat_dau_luc__lte=now, ket_thuc_luc__gt=now,
        ).filter(Exists(catalog.public_variants().filter(khuyen_mai_id=OuterRef("pk")))).exclude(gioi_han_luot_dung__lte=F("so_luot_da_dung")).distinct().order_by("ket_thuc_luc", "pk")
    selected, meta = page(query, Data(request.GET))
    return {"items": [catalog.serialize_promo(item) for item in selected], **meta}


@endpoint(("GET", "POST"), CUSTOMER)
def basket(request):
    data = request.data
    if request.method == "POST":
        cart.save_line(request.account, data.integer("bien_the_san_pham_id"),
                       quantity=data.integer("so_luong", maximum=cart.MAX_QUANTITY), append=True)
    return cart.snapshot(request.account)


@endpoint(("PATCH", "DELETE"), CUSTOMER)
def basket_line(request, product_id):
    data = request.data
    if request.method == "DELETE":
        cart.remove_line(request.account, product_id)
    else:
        quantity = data.integer("so_luong", default=None, maximum=cart.MAX_QUANTITY)
        selected = data.boolean("da_chon") if data.has("da_chon") else None
        if quantity is None and selected is None:
            raise Problem("empty_update", "Chọn số lượng hoặc trạng thái chọn mua.")
        cart.save_line(request.account, product_id, quantity=quantity, selected=selected)
    return cart.snapshot(request.account)


def _purchase_options(data):
    code = data.text("ma_giam_gia", 50, default=None)
    return {
        "shipping": data.choice("phuong_thuc_van_chuyen", tuple(orders.SHIPPING), default="TIEU_CHUAN"),
        "coupon": code.upper() if code else None,
        "channel": data.choice("kenh_thanh_toan", ("COD", "TRUC_TUYEN")),
    }


@endpoint(("POST",), CUSTOMER)
def quote(request):
    return orders.quote(request.account, **_purchase_options(request.data))


@endpoint(("POST",), CUSTOMER)
def checkout(request):
    data = request.data
    address_id = data.integer("thong_tin_ca_nhan_id", default=None)
    address = data.raw("giao_nhan", None)
    if (address_id is None) == (address is None):
        raise Problem("address_choice", "Chọn địa chỉ đã lưu hoặc nhập một địa chỉ giao nhận mới.")
    order = orders.checkout(
        request.account, **_purchase_options(data), confirmation=data.text("xac_nhan_gia", 24000),
        address_id=address_id, address=contact_fields(Data(address)) if address is not None else None,
        note=data.text("ghi_chu", 1000, default=None),
    )
    return serializers.order_detail(order), 201


@endpoint(("GET",), CUSTOMER)
def my_orders(request):
    params = Data(request.GET)
    query = orders.scoped(request.account)
    counts = {row["trang_thai_don_hang_id"]: row["n"] for row in query.order_by().values(
        "trang_thai_don_hang_id",
    ).annotate(n=Count("pk"))}
    filtered = orders.filter_orders(query, params.choice("trang_thai", (*orders.ORDER_STATES, None), default=None),
                                    params.text("q", 120, default=None))
    selected, meta = page(filtered, params)
    return {"items": [serializers.order_summary(order) for order in selected],
            "theo_trang_thai": {state: counts.get(state, 0) for state in orders.ORDER_STATES}, **meta}


@endpoint(("GET",), CUSTOMER)
def my_order(request, order_id):
    return serializers.order_detail(find(orders.scoped(request.account), pk=order_id))


@endpoint(("POST",), CUSTOMER)
def customer_order_action(request, order_id, action):
    if action == "cancel":
        item = orders.request_cancel(request.account, order_id, request.data.text("ly_do", 1000))
        return serializers.fields(item, "yeu_cau_huy_don_id", "trang_thai"), 201
    if action == "receive":
        return serializers.order_detail(orders.confirm_receipt(request.account, order_id))
    if action == "buy-again":
        return orders.repeat_order(request.account, order_id)
    raise Problem("not_found", "Không tìm thấy thao tác.", 404)


@endpoint(("POST", "PATCH", "DELETE"), CUSTOMER)
def order_review(request, order_id, line_id):
    data = request.data
    fields = {}
    if request.method == "POST" or data.has("so_sao"):
        fields["so_sao"] = data.integer("so_sao", maximum=5)
    if request.method == "POST" or data.has("noi_dung"):
        fields["noi_dung"] = data.text("noi_dung", 2000)
    images = data.images("anh", limit=5, static=True) if data.has("anh") else None
    item = reviews.save_review(request.account, order_id, line_id, fields, images, request.method)
    return serializers.review(item), 201 if request.method == "POST" else 200


@endpoint(("GET",))
def payment_methods(request):
    local_demo = bool(payment_gateways.local_demo_origin())
    return [
        {"nha_cung_cap": provider, "phuong_thuc": method,
         "co_the_bat_dau": payment_gateways.hosted_checkout_enabled(provider),
         "sandbox_cuc_bo": local_demo and provider in ("MOMO", "ZALOPAY")}
        for provider, method in payment_gateways.available().items()
    ]


@endpoint(("POST", "GET"), CUSTOMER)
def order_payments(request, order_id):
    if request.method == "GET":
        find(orders.scoped(request.account), pk=order_id)
        return [payments.public(payment) for payment in payments.scoped(request.account).filter(
            don_hang_id=order_id,
        ).order_by("-tao_luc", "-pk")]
    key = request.data.text("khoa_chong_trung", 36)
    try:
        key = UUID(key)
    except ValueError:
        request.data.invalid("khoa_chong_trung")
    item, created = payments.start(
        request.account, order_id, request.data.text("nha_cung_cap", 50), key, request.META.get("REMOTE_ADDR"),
    )
    return payments.public(item), 201 if created else 200


@endpoint(("GET", "POST"), CUSTOMER)
def payment(request, payment_id):
    item = find(payments.scoped(request.account), pk=payment_id)
    if request.method == "POST":
        accounts.hit_limit("payment-reconcile", item.pk, 3, 60)
        item = payments.reconcile(item, zalo_return=request.data.raw("zalopay_return", None))
    return payments.public(item)


@endpoint(("GET",), CUSTOMER)
def payment_qr(request, payment_id):
    item = find(payments.scoped(request.account), pk=payment_id)
    payload = payments.display_qr(item)
    if not payload:
        raise Problem("not_found", "Mã QR không có hoặc đã hết hạn.", 404)
    output = BytesIO()
    qrcode.make(payload, box_size=6).save(output)
    return HttpResponse(output.getvalue(), content_type="image/png")


@endpoint(("GET", "POST"), CUSTOMER)
def demo_payment(request, payment_id):
    if request.method == "POST":
        state = request.data.choice("ket_qua", ("THANH_CONG", "THAT_BAI", "DANG_DOI_SOAT"))
        return payments.public(payments.demo_result(request.account, payment_id, state))
    item = payments.simulated_payment(request.account, payment_id)
    return render(request, "demo_payment.html", {"payment": item})

