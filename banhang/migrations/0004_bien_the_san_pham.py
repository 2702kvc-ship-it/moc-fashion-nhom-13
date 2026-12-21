import re

import django.db.models.deletion
from django.db import migrations, models

from banhang.fields import RowVersionField, VarCharField, utc_timestamp
from banhang.models import co_noi_dung

DEPENDENTS = (
    ("anhsanpham", "AnhSanPham"),
    ("chitietgiohang", "ChiTietGioHang"),
    ("chitietdonhang", "ChiTietDonHang"),
    ("biendongkho", "BienDongKho"),
    ("yeucauhotro", "YeuCauHoTro"),
)
STATES = ("DANG_BAN", "NGUNG_BAN")
OLD_VARIANT_CONSTRAINT = "CK_SanPham_gia_va_trang_thai"
NEW_VARIANT_CONSTRAINT = "CK_BienTheSanPham_gia_va_trang_thai"


def rename_column(table, old, new):
    return f"EXEC sp_rename N'dbo.{table}.{old}', N'{new}', N'COLUMN'"


def constraint(name):
    return models.CheckConstraint(
        condition=models.Q(gia_ban__gte=0, nguong_canh_bao__gte=0, trang_thai__in=STATES), name=name,
    )


def split_catalog(apps, schema_editor):
    db = schema_editor.connection.alias
    Parent = apps.get_model("banhang", "SanPham")
    Variant = apps.get_model("banhang", "BienTheSanPham")
    options = Variant.objects.using(db)
    parents = {}
    choices = set()
    activate = set()
    for row in options.order_by("pk"):
        original = row.ten_san_pham
        parsed = re.fullmatch(r"(.+) - ([^/]{1,80}) / (S|M|L|XL|XXL|XS|Freesize|[0-9]{2,3})", original, re.IGNORECASE)
        base, color, size = (part.strip() for part in parsed.groups()) if parsed else (original, "Mặc định", "Freesize")
        demo = row.sku.startswith("MFDEMO-S")
        brand = "MỘC Fashion" if demo else row.thuong_hieu
        identity = (row.danh_muc_id, base.casefold(), (brand or "").casefold()) if parsed else ("sku", row.pk)
        option = (identity, color.casefold(), size.casefold())
        if option in choices:
            # Do not merge two existing SKUs with the same options into a single record.
            identity = ("sku", row.pk)
        choices.add(option)
        parent_id = parents.get(identity)
        if parent_id is None:
            description = row.mo_ta
            if demo and description:
                description = description.split(". Màu ", 1)[0].rstrip(".") + "."
            parent = Parent.objects.using(db).create(
                danh_muc_id=row.danh_muc_id, ten_san_pham=base, thuong_hieu=brand,
                mo_ta=description, trang_thai="NGUNG_BAN", tao_luc=row.tao_luc,
            )
            parent_id = parents[identity] = parent.pk
        if row.trang_thai == "DANG_BAN":
            activate.add(parent_id)
        options.filter(pk=row.pk).update(san_pham_id=parent_id, mau_sac=color, kich_co=size)
    for parent_id in activate:
        Parent.objects.using(db).filter(pk=parent_id).update(trang_thai="DANG_BAN")


def join_catalog(apps, schema_editor):
    db = schema_editor.connection.alias
    variants = apps.get_model("banhang", "BienTheSanPham").objects.using(db)
    for row in variants.select_related("san_pham"):
        parent = row.san_pham
        label = parent.ten_san_pham
        if (row.mau_sac, row.kich_co) != ("Mặc định", "Freesize"):
            label += f" - {row.mau_sac} / {row.kich_co}"
        variants.filter(pk=row.pk).update(
            ten_san_pham=label[:250], danh_muc_id=parent.danh_muc_id, thuong_hieu=parent.thuong_hieu,
        )


protect = django.db.models.deletion.PROTECT


class Migration(migrations.Migration):
    dependencies = [("banhang", "0003_trang_thai_don_hang")]

    operations = [
        # The SKU table and all FK objects retain their object IDs. This also preserves
        # the native FK from stock movements into the composite key of order items.
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunSQL(
                    sql=[
                        "EXEC sp_rename N'dbo.SanPham', N'BienTheSanPham'",
                        rename_column("BienTheSanPham", "san_pham_id", "bien_the_san_pham_id"),
                        *(rename_column(table, "san_pham_id", "bien_the_san_pham_id") for _, table in DEPENDENTS),
                        f"EXEC sp_rename N'dbo.{OLD_VARIANT_CONSTRAINT}', N'{NEW_VARIANT_CONSTRAINT}', N'OBJECT'",
                    ],
                    reverse_sql=[
                        f"EXEC sp_rename N'dbo.{NEW_VARIANT_CONSTRAINT}', N'{OLD_VARIANT_CONSTRAINT}', N'OBJECT'",
                        *(rename_column(table, "bien_the_san_pham_id", "san_pham_id") for _, table in DEPENDENTS),
                        rename_column("BienTheSanPham", "bien_the_san_pham_id", "san_pham_id"),
                        "EXEC sp_rename N'dbo.BienTheSanPham', N'SanPham'",
                    ],
                ),
            ],
            state_operations=[
                migrations.RemoveConstraint("sanpham", OLD_VARIANT_CONSTRAINT),
                migrations.RemoveConstraint("chitietdonhang", "UQ_ChiTietDonHang_don_va_sku"),
                migrations.RenameModel("SanPham", "BienTheSanPham"),
                migrations.AlterModelTable("bienthesanpham", "BienTheSanPham"),
                migrations.RenameField("bienthesanpham", "san_pham_id", "bien_the_san_pham_id"),
                *(migrations.RenameField(model, "san_pham", "bien_the_san_pham") for model, _ in DEPENDENTS),
                migrations.AlterField("anhsanpham", "pk", models.CompositePrimaryKey(
                    "bien_the_san_pham_id", "thu_tu", primary_key=True, blank=True, editable=False, serialize=False,
                )),
                migrations.AlterField("chitietgiohang", "pk", models.CompositePrimaryKey(
                    "gio_hang_id", "bien_the_san_pham_id", primary_key=True, blank=True, editable=False, serialize=False,
                )),
                migrations.AddConstraint("bienthesanpham", constraint(NEW_VARIANT_CONSTRAINT)),
                migrations.AddConstraint("chitietdonhang", models.UniqueConstraint(
                    fields=("don_hang", "bien_the_san_pham"), name="UQ_ChiTietDonHang_don_va_sku",
                )),
            ],
        ),
        migrations.CreateModel(
            name="SanPham",
            fields=[
                ("san_pham_id", models.BigAutoField(primary_key=True, serialize=False)),
                ("ten_san_pham", models.CharField(max_length=250)),
                ("thuong_hieu", models.CharField(max_length=100, null=True, blank=True)),
                ("mo_ta", models.TextField(null=True, blank=True)),
                ("trang_thai", VarCharField(max_length=30, default="DANG_BAN", db_default="DANG_BAN")),
                ("tao_luc", utc_timestamp()),
                ("danh_muc", models.ForeignKey(on_delete=protect, to="banhang.danhmuc")),
            ],
            options={
                "db_table": "SanPham",
                "constraints": [models.CheckConstraint(
                    condition=models.Q(trang_thai__in=STATES), name="CK_SanPham_trang_thai",
                )],
            },
        ),
        migrations.AlterField("bienthesanpham", "ten_san_pham", models.CharField(max_length=250, null=True)),
        migrations.AlterField("bienthesanpham", "danh_muc", models.ForeignKey(null=True, on_delete=protect, to="banhang.danhmuc")),
        migrations.AddField("bienthesanpham", "san_pham", models.ForeignKey(
            null=True, on_delete=protect, related_name="bien_the", to="banhang.sanpham",
        )),
        migrations.AddField("bienthesanpham", "mau_sac", models.CharField(max_length=80, null=True)),
        migrations.AddField("bienthesanpham", "kich_co", models.CharField(max_length=30, null=True)),
        migrations.RunPython(split_catalog, join_catalog),
        migrations.AlterField("bienthesanpham", "san_pham", models.ForeignKey(
            on_delete=protect, related_name="bien_the", to="banhang.sanpham",
        )),
        migrations.AlterField("bienthesanpham", "mau_sac", models.CharField(max_length=80)),
        migrations.AlterField("bienthesanpham", "kich_co", models.CharField(max_length=30)),
        migrations.RemoveField("bienthesanpham", "ten_san_pham"),
        migrations.RemoveField("bienthesanpham", "danh_muc"),
        migrations.RemoveField("bienthesanpham", "thuong_hieu"),
        migrations.AddConstraint("bienthesanpham", models.UniqueConstraint(
            fields=("san_pham", "mau_sac", "kich_co"), name="UQ_BienTheSanPham_mau_co",
        )),
        migrations.AddConstraint("bienthesanpham", models.CheckConstraint(
            condition=co_noi_dung("mau_sac") & co_noi_dung("kich_co"), name="CK_BienTheSanPham_mau_co",
        )),
        migrations.SeparateDatabaseAndState(
            database_operations=[migrations.RunSQL(
                "ALTER TABLE [SanPham] ADD [phien_ban] rowversion NOT NULL",
                "ALTER TABLE [SanPham] DROP COLUMN [phien_ban]",
            )],
            state_operations=[migrations.AddField("sanpham", "phien_ban", RowVersionField())],
        ),
    ]

