from django.db import migrations


TRANG_THAI = (
    ("CHO_THANH_TOAN", "Chờ thanh toán"),
    ("CHO_XAC_NHAN", "Chờ xác nhận"),
    ("DANG_XU_LY", "Đang xử lý"),
    ("DANG_GIAO", "Đang giao"),
    ("GIAO_THANH_CONG", "Giao thành công"),
    ("GIAO_THAT_BAI", "Giao thất bại"),
    ("HOAN_THANH", "Hoàn thành"),
    ("DA_HUY", "Đã hủy"),
    ("HET_HAN", "Hết hạn"),
)


def tao_danh_muc_trang_thai(apps, schema_editor):
    TrangThaiDonHang = apps.get_model("banhang", "TrangThaiDonHang")
    objects = TrangThaiDonHang.objects.using(schema_editor.connection.alias)
    for ma, ten in TRANG_THAI:
        objects.get_or_create(
            trang_thai_don_hang_id=ma,
            defaults={"ten_trang_thai": ten},
        )


class Migration(migrations.Migration):
    dependencies = [("banhang", "0002_sqlserver_constraints")]

    operations = [
        # Khi lùi riêng migration này, giữ các trạng thái có thể đang được đơn hàng tham chiếu.
        migrations.RunPython(tao_danh_muc_trang_thai, reverse_code=migrations.RunPython.noop),
    ]

