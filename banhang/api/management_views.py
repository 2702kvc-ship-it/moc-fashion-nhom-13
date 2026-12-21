import csv

from django.db import transaction
from django.db.models import F, Q
from django.http import HttpResponse

from banhang.models import BienDongKho, BienTheSanPham, CongViec, DanhMuc, DonHang, KhuyenMai, SanPham, TaiKhoan, ThanhToan, YeuCauHuyDon
from banhang.services import accounts, catalog, inventory, orders, payments, reports, tasks
from banhang.services.errors import Problem, find
from . import serializers
from .http import ADMIN, MANAGER, STAFF, endpoint, page
from .input import Data
from .shop_views import product_balance


def _category(item):
    return serializers.fields(item, "danh_muc_id", "ten_danh_muc", "mo_ta", "dang_hoat_dong")


@endpoint(("GET", "POST"), ADMIN)
def categories(request):
    data = request.data
    if request.method == "POST":
        category = DanhMuc.objects.create(
            ten_danh_muc=data.text("ten_danh_muc", 150), mo_ta=data.text("mo_ta", 1000, default=None),
            dang_hoat_dong=data.boolean("dang_hoat_dong", default=True),
        )
        return _category(category), 201
    params = Data(request.GET)
    query = DanhMuc.objects.order_by("ten_danh_muc", "pk")
    if params.has("q"):
        query = query.filter(ten_danh_muc__icontains=params.text("q", 100))
    selected, meta = page(query, params)
    return {"items": [_category(item) for item in selected], **meta}


@endpoint(("GET", "PATCH", "DELETE"), ADMIN)
def category(request, category_id):
    if request.method == "DELETE":
        catalog.delete_category(category_id)
        return {"thanh_cong": True}
    data = request.data
    changes = {}
    if data.has("ten_danh_muc"):
        changes["ten_danh_muc"] = data.text("ten_danh_muc", 150)
    if data.has("mo_ta"):
        changes["mo_ta"] = data.text("mo_ta", 1000, default=None)
    if data.has("dang_hoat_dong"):
        changes["dang_hoat_dong"] = data.boolean("dang_hoat_dong")
    item = find(DanhMuc.objects, pk=category_id)
    if request.method == "PATCH" and changes:
        DanhMuc.objects.filter(pk=category_id).update(**changes)
        item.refresh_from_db()
    return _category(item)


def _product_values(data, creating):
    required = {
        "danh_muc_id": lambda: data.integer("danh_muc_id"),
        "ten_san_pham": lambda: data.text("ten_san_pham", 250),
    }
    optional = {
        "thuong_hieu": lambda: data.text("thuong_hieu", 100, default=None),
        "mo_ta": lambda: data.text("mo_ta", 10000, default=None),
        "trang_thai": lambda: data.choice("trang_thai", catalog.PRODUCT_STATES),
    }
    values = {key: get() for key, get in required.items() if creating or data.has(key)}
    values.update({key: get() for key, get in optional.items() if data.has(key)})
    return values


def _product(product_id):
    query = catalog.with_variants(SanPham.objects.select_related("danh_muc"), BienTheSanPham.objects.all())
    item = find(query, pk=product_id)
    return catalog.serialize_product(item, product_balance([item]), internal=True, detail=True)


@endpoint(("GET", "POST"), ADMIN)
def products(request):
    if request.method == "POST":
        product_id = catalog.save_product(None, _product_values(request.data, True))
        return _product(product_id), 201
    params = Data(request.GET)
    query = catalog.search(SanPham.objects.select_related("danh_muc"), params.text("q", 120, default=None), internal=True)
    if params.has("danh_muc_id"):
        query = query.filter(danh_muc_id=params.integer("danh_muc_id"))
    if params.has("trang_thai"):
        query = query.filter(trang_thai=params.choice("trang_thai", catalog.PRODUCT_STATES))
    selected, meta = page(catalog.with_variants(query.order_by("-tao_luc", "-pk"), BienTheSanPham.objects.all()), params)
    items = list(selected)
    balances = product_balance(items)
    return {"items": [catalog.serialize_product(item, balances, internal=True) for item in items], **meta}


@endpoint(("GET", "PATCH", "DELETE"), ADMIN)
def product(request, product_id):
    if request.method == "PATCH":
        catalog.save_product(product_id, _product_values(request.data, False), request.data.version())
    elif request.method == "DELETE":
        catalog.save_product(product_id, {"trang_thai": "NGUNG_BAN"}, Data(request.GET).version())
    return _product(product_id)


def _variant_values(data, creating):
    required = {
        "sku": lambda: data.text("sku", 30).upper(),
        "mau_sac": lambda: data.text("mau_sac", 80),
        "kich_co": lambda: data.text("kich_co", 30),
        "gia_ban": lambda: data.money("gia_ban"),
    }
    optional = {
        "mo_ta": lambda: data.text("mo_ta", 10000, default=None),
        "khuyen_mai_id": lambda: data.integer("khuyen_mai_id", default=None),
        "nguong_canh_bao": lambda: data.integer("nguong_canh_bao", minimum=0, maximum=1000000),
        "trang_thai": lambda: data.choice("trang_thai", catalog.PRODUCT_STATES),
    }
    values = {key: get() for key, get in required.items() if creating or data.has(key)}
    values.update({key: get() for key, get in optional.items() if data.has(key)})
    if "sku" in values and not values["sku"].isascii():
        data.invalid("sku")
    return values


def _variant(item):
    return catalog.serialize_variant(item, inventory.balances([item.pk])[item.pk], internal=True)


@endpoint(("POST",), ADMIN)
def variants(request, product_id):
    data = request.data
    images = data.images("anh", limit=20, static=True) if data.has("anh") else None
    initial_stock = data.integer("ton_ban_dau", default=0, minimum=0, maximum=1000000)
    with transaction.atomic():
        item = catalog.save_variant(product_id, None, _variant_values(data, True), images)
        if initial_stock:
            inventory.record_manual(request.account, item.pk, "NHAP", initial_stock, "Tồn ban đầu")
    return _variant(item), 201


@endpoint(("GET", "PATCH", "DELETE"), ADMIN)
def variant(request, product_id, variant_id):
    data = request.data
    if request.method == "PATCH":
        images = data.images("anh", limit=20, static=True) if data.has("anh") else None
        item = catalog.save_variant(product_id, variant_id, _variant_values(data, False), images, data.version())
    elif request.method == "DELETE":
        item = catalog.save_variant(product_id, variant_id, {"trang_thai": "NGUNG_BAN"}, None, Data(request.GET).version())
    else:
        item = find(catalog.variant_query(BienTheSanPham.objects), pk=variant_id, san_pham_id=product_id)
    return _variant(item)


def _promo_fields(data, create=False):
    required = {
        "ten_chuong_trinh": lambda: data.text("ten_chuong_trinh", 200),
        "hinh_thuc": lambda: data.choice("hinh_thuc", ("PHAN_TRAM", "SO_TIEN")),
        "gia_tri_giam": lambda: data.money("gia_tri_giam", minimum=0.01),
        "bat_dau_luc": lambda: data.timestamp("bat_dau_luc"),
        "ket_thuc_luc": lambda: data.timestamp("ket_thuc_luc"),
    }
    values = {key: getter() for key, getter in required.items() if create or data.has(key)}
    if data.has("ma_giam_gia"):
        code = data.text("ma_giam_gia", 50, default=None)
        if code and (not code.isascii() or not code.replace("-", "").replace("_", "").isalnum()):
            data.invalid("ma_giam_gia")
        values["ma_giam_gia"] = code.upper() if code else None
    for key, getter in {
        "gia_tri_don_toi_thieu": lambda: data.money("gia_tri_don_toi_thieu"),
        "muc_giam_toi_da": lambda: data.money("muc_giam_toi_da", default=None, minimum=0.01),
        "gioi_han_luot_dung": lambda: data.integer("gioi_han_luot_dung", default=None, maximum=2147483647),
        "trang_thai": lambda: data.choice("trang_thai", catalog.PROMO_STATES),
    }.items():
        if data.has(key):
            values[key] = getter()
    return values


@endpoint(("GET", "POST"), ADMIN)
def promotions(request):
    if request.method == "POST":
        return catalog.serialize_promo(catalog.save_promotion(None, _promo_fields(request.data, True), False)), 201
    params = Data(request.GET)
    query = KhuyenMai.objects.order_by("-bat_dau_luc", "-pk")
    if params.has("trang_thai"):
        query = query.filter(trang_thai=params.choice("trang_thai", catalog.PROMO_STATES))
    if params.has("q"):
        keyword = params.text("q", 100)
        query = query.filter(Q(ma_giam_gia__icontains=keyword) | Q(ten_chuong_trinh__icontains=keyword))
    selected, meta = page(query, params)
    return {"items": [catalog.serialize_promo(item) for item in selected], **meta}


@endpoint(("GET", "PATCH", "DELETE"), ADMIN)
def promotion(request, promo_id):
    if request.method == "DELETE":
        catalog.delete_promotion(promo_id)
        return {"thanh_cong": True}
    if request.method == "PATCH":
        item = catalog.save_promotion(promo_id, _promo_fields(request.data),
                                      request.data.boolean("xac_nhan_sua", default=False))
    else:
        item = find(KhuyenMai.objects, pk=promo_id)
    data = catalog.serialize_promo(item)
    data["so_sku_ap_dung"] = BienTheSanPham.objects.filter(khuyen_mai=item).count()
    return data


@endpoint(("GET",), STAFF)
def order_list(request):
    params = Data(request.GET)
    query = orders.filter_orders(DonHang.objects.all(),
                                 params.choice("trang_thai", (*orders.ORDER_STATES, None), default=None),
                                 params.text("q", 120, default=None))
    if params.has("cho_huy"):
        if params.choice("cho_huy", ("1", "0")) == "1":
            query = query.filter(pk__in=YeuCauHuyDon.objects.filter(
                trang_thai="CHO_XU_LY",
            ).values("don_hang_id"))
    selected, meta = page(query, params)
    return {"items": [serializers.order_summary(order) for order in selected], **meta}


@endpoint(("GET",), STAFF)
def order(request, order_id):
    return serializers.order_detail(find(DonHang.objects, pk=order_id))


@endpoint(("POST",), STAFF)
def order_state(request, order_id):
    data = request.data
    state = data.choice("trang_thai", ("DANG_XU_LY", "DANG_GIAO", "GIAO_THANH_CONG", "GIAO_THAT_BAI"))
    note = data.text("ghi_chu", 1000) if state == "GIAO_THAT_BAI" else data.text("ghi_chu", 1000, default=None)
    item = orders.transition_staff(request.account, order_id, state, note,
                                   receipt=data.text("ma_bien_nhan_cod", 100, default=None))
    return serializers.order_detail(item)


@endpoint(("POST",), STAFF)
def cancel_decision(request, order_id):
    data = request.data
    accept = data.boolean("chap_nhan")
    reason = None if accept else data.text("ly_do_tu_choi", 1000)
    return serializers.order_detail(orders.decide_cancel(request.account, order_id, accept, reason))


@endpoint(("POST",), STAFF)
def receive_return(request, order_id):
    data = request.data
    with transaction.atomic():
        item = find(DonHang.objects.select_for_update(), pk=order_id)
        entry = inventory.accept_return(
            item, request.account, data.integer("bien_the_san_pham_id"), data.integer("so_luong", maximum=1000000),
            data.text("ly_do", 1000),
        )
    return serializers.movement(entry), 201


@endpoint(("GET",), STAFF)
def stock(request):
    params = Data(request.GET)
    query = catalog.search(BienTheSanPham.objects.order_by("pk"), params.text("q", 120, default=None), by_variant=True)
    selected, meta = page(query, params)
    products = list(selected.values("bien_the_san_pham_id", "sku", "mau_sac", "kich_co", "nguong_canh_bao", "trang_thai", ten_san_pham=F("san_pham__ten_san_pham")))
    balances = inventory.balances(item["bien_the_san_pham_id"] for item in products)
    for product in products:
        product.update(balances[product["bien_the_san_pham_id"]])
        product["canh_bao"] = product["kha_dung"] <= product["nguong_canh_bao"]
    return {"items": products, **meta}


@endpoint(("GET", "POST"), STAFF)
def stock_movements(request, product_id):
    product = find(BienTheSanPham.objects.select_related("san_pham"), pk=product_id)
    if request.method == "POST":
        data = request.data
        entry = inventory.record_manual(
            request.account, product_id, data.choice("loai", ("NHAP", "XUAT", "DIEU_CHINH")),
            data.integer("chenh_lech", minimum=-1000000, maximum=1000000), data.text("ly_do", 1000),
        )
        return serializers.movement(entry), 201
    selected, meta = page(
        BienDongKho.objects.filter(bien_the_san_pham=product).order_by("-ghi_so_luc", "-pk"),
        Data(request.GET),
    )
    return {"items": [serializers.movement(item) for item in selected], "sku": product.sku,
            "ten_san_pham": product.ten_hien_thi,
            **inventory.balances([product_id])[product_id], **meta}


@endpoint(("GET", "POST"), STAFF)
def reconcile_payment(request, order_id, payment_id):
    item = find(ThanhToan.objects, don_hang_id=order_id, pk=payment_id)
    if request.method == "POST":
        accounts.hit_limit("payment-reconcile", item.pk, 2, 60)
        item = payments.reconcile(item)
    return payments.public(item, include_navigation=False)


@endpoint(("GET",), (*ADMIN, *MANAGER))
def report(request, kind):
    if kind not in reports.KINDS:
        raise Problem("not_found", "Không tìm thấy báo cáo.", 404)
    params = Data(request.GET)
    start, end = params.date("tu_ngay"), params.date("den_ngay")
    channel = params.choice("kenh", ("COD", "TRUC_TUYEN", None), default=None)
    category_id = params.integer("danh_muc_id", default=None)
    if category_id is not None and kind != "ton-kho":
        params.invalid("danh_muc_id")
    if channel and kind in ("ton-kho", "tong-quan"):
        params.invalid("kenh")
    data = reports.report(kind, start, end, channel, category_id)
    if params.choice("format", ("json", "csv"), default="json") == "json":
        return data
    headings = {
        "tong-quan": ("tu_ngay", "den_ngay", "tien_da_thu", "so_giao_dich", "so_don", "so_luong_ban", "ton_cuoi_ky"),
        "doanh-thu": ("ngay", "so_giao_dich", "tien_da_thu"),
        "don-hang": ("ngay", "so_don"),
        "ton-kho": ("pk", "sku", "ten_san_pham", "mau_sac", "kich_co", "nguong_canh_bao", "ton_thuc_te", "dang_giu", "kha_dung", "canh_bao"),
        "hieu-qua": ("nguoi_thao_tac_id", "trang_thai_sau_id", "so_thao_tac"),
    }
    result = HttpResponse("\ufeff", content_type="text/csv; charset=utf-8")
    result["Content-Disposition"] = f'attachment; filename="moc-{kind}-{start}-{end}.csv"'
    keys = headings[kind]
    writer = csv.DictWriter(result, fieldnames=keys)
    writer.writeheader()
    for row in data["items"]:
        writer.writerow({key: _safe_csv(row[key]) for key in keys})
    return result


def _safe_csv(value):
    # Ngăn bảng tính diễn giải SKU hoặc tên do người dùng nhập thành công thức.
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


@endpoint(("GET", "POST"), MANAGER)
def task_list(request):
    if request.method == "POST":
        data = request.data
        item = tasks.save_task(request.account, None, {
            "ten_cong_viec": data.text("ten_cong_viec", 200), "noi_dung": data.text("noi_dung", 10000),
            "nguoi_duoc_giao_id": data.integer("nguoi_duoc_giao_id"), "den_han_luc": data.timestamp("den_han_luc"),
        })
        return serializers.task(item), 201
    return _task_list(request, CongViec.objects.all())


def _task_list(request, query):
    params = Data(request.GET)
    if params.has("trang_thai"):
        query = query.filter(trang_thai=params.choice("trang_thai", tasks.STATES))
    if params.has("nguoi_duoc_giao_id"):
        query = query.filter(nguoi_duoc_giao_id=params.integer("nguoi_duoc_giao_id"))
    selected, meta = page(query.order_by("den_han_luc", "pk"), params)
    return {"items": [serializers.task(item) for item in selected], **meta}


@endpoint(("GET",), MANAGER)
def assignees(request):
    params = Data(request.GET)
    query = TaiKhoan.objects.filter(vai_tro="NHAN_VIEN", trang_thai="HOAT_DONG").order_by("email", "pk")
    if params.has("q"):
        query = query.filter(email__icontains=params.text("q", 100))
    selected, meta = page(query, params)
    return {"items": list(selected.values("tai_khoan_id", "email")), **meta}


@endpoint(("GET", "PATCH", "DELETE"), MANAGER)
def task(request, task_id):
    if request.method == "GET":
        return serializers.task(find(CongViec.objects, pk=task_id))
    if request.method == "DELETE":
        return serializers.task(tasks.save_task(request.account, task_id, {"trang_thai": "DA_HUY"},
                                               Data(request.GET).version()))
    data = request.data
    changes = {}
    for key, getter in {
        "ten_cong_viec": lambda: data.text("ten_cong_viec", 200),
        "noi_dung": lambda: data.text("noi_dung", 10000),
        "nguoi_duoc_giao_id": lambda: data.integer("nguoi_duoc_giao_id"),
        "den_han_luc": lambda: data.timestamp("den_han_luc"),
        "trang_thai": lambda: data.choice("trang_thai", tasks.STATES),
    }.items():
        if data.has(key):
            changes[key] = getter()
    return serializers.task(tasks.save_task(request.account, task_id, changes, data.version()))


@endpoint(("GET",), STAFF)
def my_tasks(request):
    return _task_list(request, CongViec.objects.filter(nguoi_duoc_giao=request.account))


@endpoint(("PATCH",), STAFF)
def my_task(request, task_id):
    data = request.data
    return serializers.task(tasks.save_task(request.account, task_id, {
        "trang_thai": data.choice("trang_thai", ("DANG_THUC_HIEN", "HOAN_THANH")),
    }, data.version()))

