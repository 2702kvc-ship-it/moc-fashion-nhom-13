"""Add size runs and primary color photographs to the existing Mộc test catalog."""

import json
import re
from collections import Counter
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import URLValidator
from django.db import connection, transaction

from banhang.management.commands.seed_demo import SKU_PREFIX
from banhang.models import AnhSanPham, BienDongKho, BienTheSanPham

APPAREL_SIZES = ("S", "M", "L", "XL")
DEMO_DATABASES = ("MocFashion_Group", "MocFashion_TunnelPreview")
ROOT_SKU = re.compile(re.escape(SKU_PREFIX) + r"[0-9]{4}\Z")
MANAGED_LABEL = "Ảnh minh họa màu "
PLACEHOLDER = re.compile(r"/static/img/p[1-8]\.jpg\Z")


def asset_rows(path):
    if path is None:
        return {}
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CommandError(f"Không đọc được danh sách ảnh: {exc}") from exc
    if not isinstance(rows, list):
        raise CommandError("Danh sách ảnh phải là mảng JSON.")
    validate = URLValidator(schemes=["https"])
    assets, urls = {}, set()
    for row in rows:
        try:
            sku, url, source, product, color = (
                row[name] for name in ("template_sku", "url", "source", "product", "color")
            )
            if not ROOT_SKU.fullmatch(sku) or not 0 < len(source) <= 95 or sku in assets or url in urls:
                raise ValueError
            validate(url)
            if len(url) > 1000 or not isinstance(product, str) or not isinstance(color, str):
                raise ValueError
        except (KeyError, TypeError, ValueError, ValidationError) as exc:
            raise CommandError(f"Dòng ảnh không hợp lệ hoặc bị trùng: {row!r}") from exc
        assets[sku] = (url, source, product, color)
        urls.add(url)
    return assets


def key(variant):
    return (variant.san_pham_id, variant.mau_sac.casefold(), variant.kich_co.casefold())


def color_key(variant):
    return key(variant)[:2]


def keep_primary(photo):
    # Giữ ảnh quản trị viên đã chọn. Ảnh từ lần chạy trước có nhãn quản lý riêng.
    return photo and not PLACEHOLDER.fullmatch(photo.url) and not (photo.mo_ta_anh or "").startswith(MANAGED_LABEL)


def color_photos(roots, managed_variants, assets, dry_run):
    primary = {
        photo.bien_the_san_pham_id: photo
        for photo in AnhSanPham.objects.filter(
            bien_the_san_pham_id__in=[variant.pk for variant in managed_variants], thu_tu=1,
        )
    }
    by_color = {}
    for variant in managed_variants:
        by_color.setdefault(color_key(variant), []).append(variant)

    result = Counter()
    creates = []
    for original in roots:
        old = primary.get(original.pk)
        planned = assets.get(original.sku)
        if planned:
            url, source, _, _ = planned
            label = f"{MANAGED_LABEL}{original.mau_sac} · {source}"
        elif old:
            url, label = old.url, old.mo_ta_anh
        else:
            continue

        updates = []
        for variant in by_color[color_key(original)]:
            photo = primary.get(variant.pk)
            if photo is None:
                creates.append(AnhSanPham(
                    bien_the_san_pham=variant, thu_tu=1, url=url, mo_ta_anh=label,
                ))
            elif photo.url == url and photo.mo_ta_anh == label:
                continue
            elif keep_primary(photo):
                result["kept_custom"] += 1
            elif planned:
                updates.append(variant.pk)

        result["updated"] += len(updates)
        if updates and not dry_run:
            AnhSanPham.objects.filter(bien_the_san_pham_id__in=updates, thu_tu=1).update(url=url, mo_ta_anh=label)
    if creates and not dry_run:
        AnhSanPham.objects.bulk_create(creates, batch_size=80)
    result["added"] = len(creates)
    return result


class Command(BaseCommand):
    help = "Bổ sung cỡ S/M/L/XL và ảnh theo màu cho bộ SKU mẫu Mộc Fashion."

    def add_arguments(self, parser):
        parser.add_argument("--images", type=Path, help="Tệp JSON đã đối chiếu ảnh theo SKU mẫu gốc.")
        parser.add_argument("--dry-run", action="store_true", help="Đếm thao tác dự kiến.")

    def handle(self, *args, images, dry_run, **options):
        is_demo_database = connection.settings_dict["NAME"] in DEMO_DATABASES
        if connection.vendor != "microsoft" or not (settings.DEBUG or is_demo_database):
            raise CommandError("Lệnh này dành cho cơ sở dữ liệu demo Mộc Fashion trên SQL Server.")
        assets = asset_rows(images)
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("""
                    DECLARE @lock_result int;
                    EXEC @lock_result = sys.sp_getapplock
                        @Resource=N'MocFashion.seed_demo', @LockMode='Exclusive',
                        @LockOwner='Transaction', @LockTimeout=10000;
                    IF @lock_result < 0 THROW 51000, 'Cannot lock the demo catalog.', 1;
                """)
            roots = [
                variant for variant in BienTheSanPham.objects.filter(sku__startswith=SKU_PREFIX)
                .select_related("san_pham__danh_muc").order_by("pk")
                if ROOT_SKU.fullmatch(variant.sku)
            ]
            if not roots:
                raise CommandError("Chạy seed_demo để tạo các SKU mẫu trước.")
            if len({color_key(variant) for variant in roots}) != len(roots):
                raise CommandError("Bộ mẫu có nhiều SKU gốc trùng màu. Cần kiểm tra trước khi tạo cỡ mới.")
            unknown = assets.keys() - {variant.sku for variant in roots}
            if unknown:
                raise CommandError(f"Tệp ảnh có SKU ngoài dữ liệu mẫu: {', '.join(sorted(unknown))}")
            for variant in roots:
                if variant.sku in assets and assets[variant.sku][2:] != (
                    variant.san_pham.ten_san_pham, variant.mau_sac,
                ):
                    raise CommandError(f"Mẫu hoặc màu của {variant.sku} không khớp với tệp ảnh.")

            parents = {variant.san_pham_id for variant in roots}
            current = list(BienTheSanPham.objects.filter(san_pham_id__in=parents).order_by("pk"))
            options_in_db = {key(variant) for variant in current}
            skus_in_db = {variant.sku.upper() for variant in current}
            pending = []
            for root in roots:
                if root.san_pham.danh_muc.ten_danh_muc == "Túi và phụ kiện":
                    continue
                for size in APPAREL_SIZES:
                    if (*color_key(root), size.casefold()) in options_in_db:
                        continue
                    sku = f"MFDEMO-V{root.sku.removeprefix(SKU_PREFIX)}-{size}"
                    if sku in skus_in_db:
                        raise CommandError(f"Mã biến thể {sku} đang được dùng với màu hoặc cỡ khác.")
                    pending.append(BienTheSanPham(
                        san_pham_id=root.san_pham_id, sku=sku, mau_sac=root.mau_sac, kich_co=size,
                        gia_ban=root.gia_ban, khuyen_mai_id=root.khuyen_mai_id,
                        nguong_canh_bao=root.nguong_canh_bao, trang_thai=root.trang_thai,
                    ))
            if pending and not dry_run:
                BienTheSanPham.objects.bulk_create(pending, batch_size=80)
                added = list(BienTheSanPham.objects.filter(sku__in=[variant.sku for variant in pending]))
                BienDongKho.objects.bulk_create([
                    BienDongKho(
                        bien_the_san_pham=variant, loai="NHAP",
                        chenh_lech=14 + (int(variant.sku[8:12]) + APPAREL_SIZES.index(variant.kich_co) * 7) % 26,
                        ly_do="Tồn mẫu ban đầu cho cỡ bổ sung",
                    )
                    for variant in added
                ], batch_size=80)
                current.extend(added)

            root_skus = {variant.sku for variant in roots}
            size_skus = {
                f"MFDEMO-V{variant.sku.removeprefix(SKU_PREFIX)}-{size}"
                for variant in roots for size in APPAREL_SIZES
            }
            source_colors = {color_key(variant) for variant in roots}
            managed = [
                variant for variant in current
                if (variant.sku in root_skus or variant.sku in size_skus) and color_key(variant) in source_colors
            ]
            counts = color_photos(roots, managed, assets, dry_run)
            if dry_run:
                self.stdout.write("Dự kiến thao tác. Ảnh của SKU chưa tạo được đếm ở lần ghi.")
            self.stdout.write(
                f"Mẫu: {len(parents)} | Màu theo mẫu: {len(roots)} | "
                f"Cỡ mới: {len(pending)} | Màu có URL mới: {len(assets)} | "
                f"Ảnh thêm: {counts['added']} | Ảnh cập nhật: {counts['updated']} | "
                f"Ảnh riêng giữ lại: {counts['kept_custom']}"
            )

