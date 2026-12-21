from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Exists, Func, OuterRef, Prefetch, Q, Subquery, Value
from django.db.models.functions import Replace
from django.utils import timezone

from banhang.models import AnhSanPham, BienTheSanPham, ChiTietDonHang, DanhMuc, KhuyenMai, SanPham
from .errors import Problem, find

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
PROMO_STATES = ("NHAP", "KICH_HOAT", "TAM_DUNG", "KET_THUC")
PRODUCT_STATES = ("DANG_BAN", "NGUNG_BAN")


def money(amount):
    return Decimal(amount).quantize(CENT, rounding=ROUND_HALF_UP)


def active(promo, at):
    return (
        promo.trang_thai == "KICH_HOAT" and promo.bat_dau_luc <= at < promo.ket_thuc_luc
        and (promo.gioi_han_luot_dung is None or promo.so_luot_da_dung < promo.gioi_han_luot_dung)
    )


def public_variants():
    return BienTheSanPham.objects.filter(
        trang_thai="DANG_BAN", san_pham__trang_thai="DANG_BAN", san_pham__danh_muc__dang_hoat_dong=True,
    )


def is_sellable(variant):
    product = variant.san_pham
    return variant.trang_thai == product.trang_thai == "DANG_BAN" and product.danh_muc.dang_hoat_dong


def public_products(variants=None):
    variants = public_variants() if variants is None else variants
    children = variants.filter(san_pham_id=OuterRef("pk")).order_by("gia_ban", "pk")
    return SanPham.objects.select_related("danh_muc").filter(Exists(children)).annotate(
        gia_thap_nhat=Subquery(children.values("gia_ban")[:1]),
    )


def variant_query(query):
    return query.select_related("san_pham__danh_muc", "khuyen_mai").prefetch_related(
        Prefetch("anhsanpham_set", queryset=AnhSanPham.objects.order_by("thu_tu")),
    )


def with_variants(query, variants):
    return query.prefetch_related(Prefetch("bien_the", queryset=variant_query(variants).order_by("pk")))


def search(query, keyword, *, by_variant=False, internal=False):
    if not keyword:
        return query
    keyword = keyword.replace("Đ", "D").replace("đ", "d")
    collation = "%(expressions)s COLLATE Latin1_General_100_CI_AI"
    prefix = "san_pham__" if by_variant else ""
    query = query.alias(
        search_name=Func(Replace(prefix + "ten_san_pham", Value("đ"), Value("d")), template=collation),
        search_brand=Func(Replace(prefix + "thuong_hieu", Value("đ"), Value("d")), template=collation),
    )
    matches = Q(search_name__contains=keyword) | Q(search_brand__contains=keyword)
    if by_variant:
        return query.filter(matches | Q(sku__icontains=keyword) | Q(mau_sac__icontains=keyword) | Q(kich_co__iexact=keyword))
    sku_scope = BienTheSanPham.objects.all() if internal else public_variants()
    sku = sku_scope.filter(san_pham_id=OuterRef("pk"), sku__icontains=keyword)
    return query.filter(matches | Exists(sku))


def serialize_variant(variant, balance, *, internal=False, now=None):
    promo = variant.khuyen_mai
    visible = promo and (internal or active(promo, now or timezone.now()))
    result = {
        "bien_the_san_pham_id": variant.pk, "san_pham_id": variant.san_pham_id,
        "sku": variant.sku, "mau_sac": variant.mau_sac, "kich_co": variant.kich_co,
        "mo_ta": variant.mo_ta, "gia_ban": variant.gia_ban,
        "trang_thai": variant.trang_thai, "kha_dung": max(0, balance["kha_dung"]),
        "khuyen_mai_id": promo.pk if visible else None,
        "anh": [
            {"url": image.url, "thu_tu": image.thu_tu, "mo_ta_anh": image.mo_ta_anh}
            for image in variant.anhsanpham_set.all()
        ],
    }
    if internal:
        result.update(balance, nguong_canh_bao=variant.nguong_canh_bao, phien_ban=bytes(variant.phien_ban).hex())
    elif visible:
        result["khuyen_mai"] = serialize_promo(promo)
    return result


def serialize_product(product, balances, *, internal=False, detail=False):
    now = timezone.now()
    variants = list(product.bien_the.all())
    available = [variant for variant in variants if balances[variant.pk]["kha_dung"] > 0]
    ordered = available + [variant for variant in variants if balances[variant.pk]["kha_dung"] <= 0]
    cover = next((list(variant.anhsanpham_set.all())[0] for variant in ordered if variant.anhsanpham_set.all()), None)
    prices = [variant.gia_ban for variant in variants]
    data = {
        "san_pham_id": product.pk, "danh_muc_id": product.danh_muc_id,
        "ten_danh_muc": product.danh_muc.ten_danh_muc, "ten_san_pham": product.ten_san_pham,
        "thuong_hieu": product.thuong_hieu, "mo_ta": product.mo_ta, "trang_thai": product.trang_thai,
        "gia_thap_nhat": min(prices, default=None), "gia_cao_nhat": max(prices, default=None),
        "kha_dung": sum(max(0, balances[variant.pk]["kha_dung"]) for variant in variants),
        "co_khuyen_mai": any(variant.khuyen_mai and active(variant.khuyen_mai, now) for variant in variants),
        "so_bien_the": len(variants), "mau_sac": list(dict.fromkeys(variant.mau_sac for variant in variants)),
        "anh": [{"url": cover.url, "mo_ta_anh": cover.mo_ta_anh}] if cover else [],
    }
    if detail:
        data["bien_the"] = [
            serialize_variant(variant, balances[variant.pk], internal=internal, now=now)
            for variant in variants
        ]
    if internal:
        data["phien_ban"] = bytes(product.phien_ban).hex()
    return data


def serialize_promo(promo):
    return {key: getattr(promo, key) for key in (
        "khuyen_mai_id", "ten_chuong_trinh", "ma_giam_gia", "hinh_thuc", "gia_tri_giam",
        "bat_dau_luc", "ket_thuc_luc", "gia_tri_don_toi_thieu", "muc_giam_toi_da",
        "gioi_han_luot_dung", "so_luot_da_dung", "trang_thai",
    )}


def _validate(model):
    try:
        model.full_clean(validate_unique=False, validate_constraints=False)
    except ValidationError as exc:
        raise Problem("invalid_fields", "Thông tin không hợp lệ.", fields=exc.message_dict) from exc


@transaction.atomic
def save_product(product_id, values, version=None):
    product = find(SanPham.objects.select_for_update(), pk=product_id) if product_id else SanPham()
    if product_id and bytes(product.phien_ban) != version:
        raise Problem("stale_version", "Sản phẩm đã thay đổi. Hãy tải lại.", 409)
    for field, value in values.items():
        setattr(product, field, value)
    _validate(product)
    product.save()
    return product.pk


@transaction.atomic
def save_variant(product_id, variant_id, values, images, version=None):
    if variant_id:
        variant = find(BienTheSanPham.objects.select_for_update(), pk=variant_id, san_pham_id=product_id)
        if bytes(variant.phien_ban) != version:
            raise Problem("stale_version", "Biến thể đã thay đổi. Hãy tải lại.", 409)
    else:
        find(SanPham.objects, pk=product_id)
        variant = BienTheSanPham(san_pham_id=product_id)
    campaign = values.get("khuyen_mai_id")
    if campaign and variant.khuyen_mai_id not in (None, campaign):
        raise Problem("promotion_conflict", "Hãy gỡ chương trình hiện tại trước khi gán chương trình mới.", 409)
    identity_changed = variant_id and any(
        name in values and getattr(variant, name) != values[name] for name in ("sku", "mau_sac", "kich_co")
    )
    if identity_changed and ChiTietDonHang.objects.filter(bien_the_san_pham=variant).exists():
        raise Problem("variant_in_orders", "SKU, màu và kích cỡ của biến thể đã có đơn mua được giữ để đối chiếu.", 409)
    for field, value in values.items():
        setattr(variant, field, value)
    _validate(variant)
    if BienTheSanPham.objects.filter(
        san_pham_id=product_id, mau_sac__iexact=variant.mau_sac, kich_co__iexact=variant.kich_co,
    ).exclude(pk=variant.pk).exists():
        raise Problem("duplicate_variant", "Mẫu này đã có biến thể với cùng màu và kích cỡ.", 409)
    variant.save()
    if images is not None:
        AnhSanPham.objects.filter(bien_the_san_pham=variant).delete()
        AnhSanPham.objects.bulk_create([AnhSanPham(bien_the_san_pham=variant, **image) for image in images])
    return variant_query(BienTheSanPham.objects).get(pk=variant.pk)


@transaction.atomic
def delete_category(category_id):
    category = find(DanhMuc.objects.select_for_update(), pk=category_id)
    if SanPham.objects.filter(danh_muc=category).exists():
        raise Problem("category_in_use", "Danh mục đang có sản phẩm. Có thể tắt hiển thị.", 409)
    category.delete()


@transaction.atomic
def save_promotion(promo_id, values, confirm_edit):
    promo = find(KhuyenMai.objects.select_for_update(), pk=promo_id) if promo_id else KhuyenMai()
    if promo_id and active(promo, timezone.now()) and values.keys() - {"trang_thai"} and not confirm_edit:
        raise Problem("confirm_promo_edit", "Cần xác nhận khi sửa chương trình đang diễn ra.", 409)
    for field, value in values.items():
        setattr(promo, field, value)
    _validate(promo)
    if promo.bat_dau_luc >= promo.ket_thuc_luc or (promo.hinh_thuc == "PHAN_TRAM" and promo.gia_tri_giam > 100):
        raise Problem("invalid_promotion", "Thời gian hoặc mức giảm không hợp lệ.")
    if promo.gioi_han_luot_dung is not None and promo.gioi_han_luot_dung < promo.so_luot_da_dung:
        raise Problem("invalid_limit", "Giới hạn lượt thấp hơn số lượt đã dùng.")
    if promo.ma_giam_gia and KhuyenMai.objects.exclude(pk=promo.pk).filter(ma_giam_gia=promo.ma_giam_gia).exists():
        raise Problem("duplicate_coupon", "Mã giảm giá đã được sử dụng.", 409)
    promo.save()
    return promo


@transaction.atomic
def delete_promotion(promo_id):
    promo = find(KhuyenMai.objects.select_for_update(), pk=promo_id)
    if promo.so_luot_da_dung or promo.trang_thai != "NHAP" or BienTheSanPham.objects.filter(khuyen_mai=promo).exists():
        raise Problem("promotion_in_use", "Chỉ xóa chương trình nháp chưa gắn sản phẩm. Có thể kết thúc chương trình.", 409)
    promo.delete()

