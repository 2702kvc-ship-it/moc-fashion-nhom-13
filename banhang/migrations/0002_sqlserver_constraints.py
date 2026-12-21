from django.db import migrations

from banhang.fields import RowVersionField


class Migration(migrations.Migration):
    dependencies = [("banhang", "0001_initial")]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunSQL(
                    sql=[
                        "ALTER TABLE [CongViec] ADD [phien_ban] rowversion NOT NULL",
                        "ALTER TABLE [SanPham] ADD [phien_ban] rowversion NOT NULL",
                        "ALTER TABLE [DonHang] ADD [phien_ban] rowversion NOT NULL",
                    ],
                    reverse_sql=[
                        "ALTER TABLE [DonHang] DROP COLUMN [phien_ban]",
                        "ALTER TABLE [SanPham] DROP COLUMN [phien_ban]",
                        "ALTER TABLE [CongViec] DROP COLUMN [phien_ban]",
                    ],
                ),
            ],
            state_operations=[
                migrations.AddField(model_name="congviec", name="phien_ban", field=RowVersionField()),
                migrations.AddField(model_name="sanpham", name="phien_ban", field=RowVersionField()),
                migrations.AddField(model_name="donhang", name="phien_ban", field=RowVersionField()),
            ],
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE [BienDongKho] WITH CHECK ADD CONSTRAINT [FK_BienDongKho_ChiTietDonHang] "
                "FOREIGN KEY ([don_hang_id], [san_pham_id]) "
                "REFERENCES [ChiTietDonHang] ([don_hang_id], [san_pham_id])"
            ),
            reverse_sql="ALTER TABLE [BienDongKho] DROP CONSTRAINT [FK_BienDongKho_ChiTietDonHang]",
        ),
    ]

