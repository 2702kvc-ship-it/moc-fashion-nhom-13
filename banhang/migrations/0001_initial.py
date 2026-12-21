import banhang.fields
import django.db.models.deletion
import django.db.models.expressions
import django.db.models.functions.text
import django.db.models.lookups
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='ChiTietDonHang',
            fields=[
                ('chi_tiet_don_hang_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('so_luong', models.IntegerField()),
                ('don_gia_ban_dau', models.DecimalField(decimal_places=2, max_digits=19)),
                ('tien_giam', models.DecimalField(db_default=0, decimal_places=2, default=0, max_digits=19)),
                ('so_luong_dang_giu', models.IntegerField(db_default=0, default=0)),
            ],
            options={
                'db_table': 'ChiTietDonHang',
            },
        ),
        migrations.CreateModel(
            name='DanhMuc',
            fields=[
                ('danh_muc_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('ten_danh_muc', models.CharField(max_length=150)),
                ('mo_ta', models.CharField(blank=True, max_length=1000, null=True)),
                ('dang_hoat_dong', models.BooleanField(db_default=True, default=True)),
            ],
            options={
                'db_table': 'DanhMuc',
            },
        ),
        migrations.CreateModel(
            name='DonHang',
            fields=[
                ('don_hang_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('ma_don_hang', banhang.fields.VarCharField(max_length=30, unique=True)),
                ('dat_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
                ('ghi_chu', models.CharField(blank=True, max_length=1000, null=True)),
                ('phuong_thuc_van_chuyen', models.CharField(max_length=100)),
                ('phi_van_chuyen', models.DecimalField(db_default=0, decimal_places=2, default=0, max_digits=19)),
                ('kenh_thanh_toan', banhang.fields.VarCharField(max_length=30)),
                ('het_han_giu_hang_luc', banhang.fields.DateTime3Field(blank=True, null=True)),
            ],
            options={
                'db_table': 'DonHang',
            },
        ),
        migrations.CreateModel(
            name='GioHang',
            fields=[
                ('gio_hang_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('cap_nhat_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
            ],
            options={
                'db_table': 'GioHang',
            },
        ),
        migrations.CreateModel(
            name='TrangThaiDonHang',
            fields=[
                ('trang_thai_don_hang_id', banhang.fields.VarCharField(max_length=30, primary_key=True, serialize=False)),
                ('ten_trang_thai', models.CharField(max_length=100)),
            ],
            options={
                'db_table': 'TrangThaiDonHang',
            },
        ),
        migrations.CreateModel(
            name='DanhGia',
            fields=[
                ('danh_gia_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('so_sao', banhang.fields.TinyIntegerField()),
                ('noi_dung', models.CharField(max_length=2000)),
                ('tao_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
                ('cap_nhat_luc', banhang.fields.DateTime3Field(blank=True, null=True)),
                ('trang_thai', banhang.fields.VarCharField(db_default='HIEN_THI', default='HIEN_THI', max_length=30)),
                ('chi_tiet_don_hang', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, to='banhang.chitietdonhang')),
            ],
            options={
                'db_table': 'DanhGia',
            },
        ),
        migrations.CreateModel(
            name='AnhDanhGia',
            fields=[
                ('pk', models.CompositePrimaryKey('danh_gia_id', 'thu_tu', blank=True, editable=False, primary_key=True, serialize=False)),
                ('thu_tu', models.SmallIntegerField()),
                ('url', models.CharField(max_length=1000)),
                ('mo_ta_anh', models.CharField(blank=True, max_length=250, null=True)),
                ('danh_gia', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.danhgia')),
            ],
            options={
                'db_table': 'AnhDanhGia',
            },
        ),
        migrations.AddField(
            model_name='chitietdonhang',
            name='don_hang',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.donhang'),
        ),
        migrations.CreateModel(
            name='KhuyenMai',
            fields=[
                ('khuyen_mai_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('ten_chuong_trinh', models.CharField(max_length=200)),
                ('ma_giam_gia', banhang.fields.VarCharField(blank=True, max_length=50, null=True)),
                ('hinh_thuc', banhang.fields.VarCharField(max_length=30)),
                ('gia_tri_giam', models.DecimalField(decimal_places=2, max_digits=19)),
                ('bat_dau_luc', banhang.fields.DateTime3Field()),
                ('ket_thuc_luc', banhang.fields.DateTime3Field()),
                ('gia_tri_don_toi_thieu', models.DecimalField(db_default=0, decimal_places=2, default=0, max_digits=19)),
                ('muc_giam_toi_da', models.DecimalField(blank=True, decimal_places=2, max_digits=19, null=True)),
                ('gioi_han_luot_dung', models.IntegerField(blank=True, null=True)),
                ('so_luot_da_dung', models.IntegerField(db_default=0, default=0)),
                ('trang_thai', banhang.fields.VarCharField(db_default='NHAP', default='NHAP', max_length=30)),
            ],
            options={
                'db_table': 'KhuyenMai',
                'constraints': [models.CheckConstraint(condition=models.Q(('gia_tri_giam__gt', 0), models.Q(('hinh_thuc', 'SO_TIEN'), models.Q(('gia_tri_giam__lte', 100), ('hinh_thuc', 'PHAN_TRAM')), _connector='OR')), name='CK_KhuyenMai_hinh_thuc_va_gia_tri'), models.CheckConstraint(condition=models.Q(('gia_tri_don_toi_thieu__gte', 0), ('ket_thuc_luc__gte', models.F('bat_dau_luc')), models.Q(('muc_giam_toi_da__isnull', True), ('muc_giam_toi_da__gt', 0), _connector='OR')), name='CK_KhuyenMai_thoi_gian_va_nguong'), models.CheckConstraint(condition=models.Q(('so_luot_da_dung__gte', 0), models.Q(('gioi_han_luot_dung__isnull', True), models.Q(('gioi_han_luot_dung__gt', 0), ('so_luot_da_dung__lte', models.F('gioi_han_luot_dung'))), _connector='OR')), name='CK_KhuyenMai_luot_dung'), models.CheckConstraint(condition=models.Q(('trang_thai__in', ('NHAP', 'KICH_HOAT', 'TAM_DUNG', 'KET_THUC'))), name='CK_KhuyenMai_trang_thai'), models.UniqueConstraint(condition=models.Q(('ma_giam_gia__isnull', False)), fields=('ma_giam_gia',), name='UX_KhuyenMai_ma_giam_gia')],
            },
        ),
        migrations.CreateModel(
            name='SanPham',
            fields=[
                ('san_pham_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('sku', banhang.fields.VarCharField(max_length=30, unique=True)),
                ('ten_san_pham', models.CharField(max_length=250)),
                ('thuong_hieu', models.CharField(blank=True, max_length=100, null=True)),
                ('mo_ta', models.TextField(blank=True, null=True)),
                ('gia_ban', models.DecimalField(decimal_places=2, max_digits=19)),
                ('nguong_canh_bao', models.IntegerField(db_default=5, default=5)),
                ('trang_thai', banhang.fields.VarCharField(db_default='DANG_BAN', default='DANG_BAN', max_length=30)),
                ('tao_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
                ('danh_muc', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.danhmuc')),
                ('khuyen_mai', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='banhang.khuyenmai')),
            ],
            options={
                'db_table': 'SanPham',
            },
        ),
        migrations.CreateModel(
            name='ChiTietGioHang',
            fields=[
                ('pk', models.CompositePrimaryKey('gio_hang_id', 'san_pham_id', blank=True, editable=False, primary_key=True, serialize=False)),
                ('so_luong', models.IntegerField()),
                ('da_chon', models.BooleanField(db_default=True, default=True)),
                ('gio_hang', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.giohang')),
                ('san_pham', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.sanpham')),
            ],
            options={
                'db_table': 'ChiTietGioHang',
            },
        ),
        migrations.AddField(
            model_name='chitietdonhang',
            name='san_pham',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.sanpham'),
        ),
        migrations.CreateModel(
            name='AnhSanPham',
            fields=[
                ('pk', models.CompositePrimaryKey('san_pham_id', 'thu_tu', blank=True, editable=False, primary_key=True, serialize=False)),
                ('thu_tu', models.SmallIntegerField()),
                ('url', models.CharField(max_length=1000)),
                ('mo_ta_anh', models.CharField(blank=True, max_length=250, null=True)),
                ('san_pham', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.sanpham')),
            ],
            options={
                'db_table': 'AnhSanPham',
            },
        ),
        migrations.CreateModel(
            name='TaiKhoan',
            fields=[
                ('tai_khoan_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('email', banhang.fields.VarCharField(max_length=254, unique=True)),
                ('so_dien_thoai', banhang.fields.VarCharField(max_length=20, unique=True)),
                ('mat_khau_bam', banhang.fields.VarCharField(max_length=255)),
                ('vai_tro', banhang.fields.VarCharField(db_default='KHACH_HANG', default='KHACH_HANG', max_length=30)),
                ('trang_thai', banhang.fields.VarCharField(db_default='CHO_XAC_NHAN', default='CHO_XAC_NHAN', max_length=30)),
                ('tao_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
            ],
            options={
                'db_table': 'TaiKhoan',
                'constraints': [models.CheckConstraint(condition=models.Q(('vai_tro__in', ('KHACH_HANG', 'NHAN_VIEN', 'ADMIN', 'QUAN_LY'))), name='CK_TaiKhoan_vai_tro'), models.CheckConstraint(condition=models.Q(('trang_thai__in', ('CHO_XAC_NHAN', 'HOAT_DONG', 'KHOA', 'VO_HIEU'))), name='CK_TaiKhoan_trang_thai')],
            },
        ),
        migrations.CreateModel(
            name='PhieuXacThuc',
            fields=[
                ('phieu_xac_thuc_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('muc_dich', banhang.fields.VarCharField(max_length=30)),
                ('otp_bam', models.BinaryField(max_length=64)),
                ('tao_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
                ('het_han_luc', banhang.fields.DateTime3Field()),
                ('dung_luc', banhang.fields.DateTime3Field(blank=True, null=True)),
                ('so_lan_sai', banhang.fields.TinyIntegerField(db_default=0, default=0)),
                ('tai_khoan', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.taikhoan')),
            ],
            options={
                'db_table': 'PhieuXacThuc',
            },
        ),
        migrations.AddField(
            model_name='giohang',
            name='tai_khoan',
            field=models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, to='banhang.taikhoan'),
        ),
        migrations.CreateModel(
            name='CongViec',
            fields=[
                ('cong_viec_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('ten_cong_viec', models.CharField(max_length=200)),
                ('noi_dung', models.TextField()),
                ('tao_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
                ('den_han_luc', banhang.fields.DateTime3Field()),
                ('trang_thai', banhang.fields.VarCharField(db_default='CHUA_THUC_HIEN', default='CHUA_THUC_HIEN', max_length=30)),
                ('nguoi_duoc_giao', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='cong_viec_duoc_giao', to='banhang.taikhoan')),
                ('nguoi_tao', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='cong_viec_da_tao', to='banhang.taikhoan')),
            ],
            options={
                'db_table': 'CongViec',
            },
        ),
        migrations.CreateModel(
            name='BienDongKho',
            fields=[
                ('bien_dong_kho_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('don_hang_id', models.BigIntegerField(blank=True, null=True)),
                ('loai', banhang.fields.VarCharField(max_length=30)),
                ('chenh_lech', models.IntegerField()),
                ('ghi_so_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
                ('ly_do', models.CharField(max_length=1000)),
                ('san_pham', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.sanpham')),
                ('nguoi_thao_tac', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='banhang.taikhoan')),
            ],
            options={
                'db_table': 'BienDongKho',
            },
        ),
        migrations.CreateModel(
            name='ThanhToan',
            fields=[
                ('thanh_toan_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('phuong_thuc', banhang.fields.VarCharField(max_length=30)),
                ('nha_cung_cap', banhang.fields.VarCharField(blank=True, max_length=50, null=True)),
                ('so_tien', models.DecimalField(decimal_places=2, max_digits=19)),
                ('trang_thai', banhang.fields.VarCharField(db_default='KHOI_TAO', default='KHOI_TAO', max_length=30)),
                ('ma_giao_dich_doi_tac', banhang.fields.VarCharField(blank=True, max_length=100, null=True)),
                ('khoa_chong_trung', banhang.fields.UniqueIdentifierField(blank=True, null=True)),
                ('du_lieu_dieu_huong', models.TextField(blank=True, null=True)),
                ('tao_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
                ('het_han_luc', banhang.fields.DateTime3Field(blank=True, null=True)),
                ('thanh_toan_luc', banhang.fields.DateTime3Field(blank=True, null=True)),
                ('don_hang', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.donhang')),
                ('nguoi_xac_nhan', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='banhang.taikhoan')),
            ],
            options={
                'db_table': 'ThanhToan',
            },
        ),
        migrations.CreateModel(
            name='ThongTinCaNhan',
            fields=[
                ('thong_tin_ca_nhan_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('loai_ho_so', banhang.fields.VarCharField(max_length=30)),
                ('ho_ten', models.CharField(max_length=150)),
                ('ngay_sinh', models.DateField(blank=True, null=True)),
                ('dia_chi', models.CharField(blank=True, max_length=500, null=True)),
                ('anh_dai_dien_url', models.CharField(blank=True, max_length=1000, null=True)),
                ('email_lien_he', banhang.fields.VarCharField(blank=True, max_length=254, null=True)),
                ('so_dien_thoai_lien_he', banhang.fields.VarCharField(blank=True, max_length=20, null=True)),
                ('la_mac_dinh', models.BooleanField(db_default=False, default=False)),
                ('tao_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
                ('ngung_su_dung_luc', banhang.fields.DateTime3Field(blank=True, null=True)),
                ('tai_khoan', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='banhang.taikhoan')),
            ],
            options={
                'db_table': 'ThongTinCaNhan',
            },
        ),
        migrations.AddField(
            model_name='donhang',
            name='thong_tin_ca_nhan',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.thongtincanhan'),
        ),
        migrations.CreateModel(
            name='LichSuDonHang',
            fields=[
                ('lich_su_don_hang_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('chuyen_trang_thai_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
                ('ghi_chu', models.CharField(blank=True, max_length=1000, null=True)),
                ('don_hang', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.donhang')),
                ('nguoi_thao_tac', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='banhang.taikhoan')),
                ('trang_thai_sau', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='su_kien_vao_trang_thai', to='banhang.trangthaidonhang')),
                ('trang_thai_truoc', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='su_kien_roi_trang_thai', to='banhang.trangthaidonhang')),
            ],
            options={
                'db_table': 'LichSuDonHang',
            },
        ),
        migrations.AddField(
            model_name='donhang',
            name='trang_thai_don_hang',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.trangthaidonhang'),
        ),
        migrations.CreateModel(
            name='YeuCauHoTro',
            fields=[
                ('yeu_cau_ho_tro_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('loai', banhang.fields.VarCharField(max_length=30)),
                ('chu_de', models.CharField(max_length=200)),
                ('noi_dung', models.TextField()),
                ('gui_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
                ('trang_thai', banhang.fields.VarCharField(db_default='CHO_XU_LY', default='CHO_XU_LY', max_length=30)),
                ('don_hang', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='banhang.donhang')),
                ('nguoi_xu_ly', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='banhang.taikhoan')),
                ('san_pham', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='banhang.sanpham')),
                ('thong_tin_ca_nhan', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.thongtincanhan')),
            ],
            options={
                'db_table': 'YeuCauHoTro',
            },
        ),
        migrations.CreateModel(
            name='TraoDoiHoTro',
            fields=[
                ('trao_doi_ho_tro_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('noi_dung', models.TextField()),
                ('tao_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
                ('ben_gui', banhang.fields.VarCharField(max_length=30)),
                ('trang_thai_gui', banhang.fields.VarCharField(db_default='CHO_GUI', default='CHO_GUI', max_length=30)),
                ('tai_khoan', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='banhang.taikhoan')),
                ('yeu_cau_ho_tro', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.yeucauhotro')),
            ],
            options={
                'db_table': 'TraoDoiHoTro',
            },
        ),
        migrations.CreateModel(
            name='YeuCauHuyDon',
            fields=[
                ('yeu_cau_huy_don_id', models.BigAutoField(primary_key=True, serialize=False)),
                ('ly_do', models.CharField(max_length=1000)),
                ('gui_luc', banhang.fields.DateTime3Field(db_default=models.Func(arity=0, function='SYSUTCDATETIME', output_field=models.DateTimeField()), default=django.utils.timezone.now)),
                ('trang_thai', banhang.fields.VarCharField(db_default='CHO_XU_LY', default='CHO_XU_LY', max_length=30)),
                ('xu_ly_luc', banhang.fields.DateTime3Field(blank=True, null=True)),
                ('ly_do_tu_choi', models.CharField(blank=True, max_length=1000, null=True)),
                ('don_hang', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='banhang.donhang')),
                ('tai_khoan', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='banhang.taikhoan')),
            ],
            options={
                'db_table': 'YeuCauHuyDon',
            },
        ),
        migrations.AddConstraint(
            model_name='danhgia',
            constraint=models.CheckConstraint(condition=models.Q(('so_sao__range', (1, 5)), ('trang_thai__in', ('HIEN_THI', 'DA_AN'))), name='CK_DanhGia_so_sao_va_trang_thai'),
        ),
        migrations.AddConstraint(
            model_name='anhdanhgia',
            constraint=models.CheckConstraint(condition=models.Q(('thu_tu__gt', 0)), name='CK_AnhDanhGia_thu_tu'),
        ),
        migrations.AddConstraint(
            model_name='sanpham',
            constraint=models.CheckConstraint(condition=models.Q(('gia_ban__gte', 0), ('nguong_canh_bao__gte', 0), ('trang_thai__in', ('DANG_BAN', 'NGUNG_BAN'))), name='CK_SanPham_gia_va_trang_thai'),
        ),
        migrations.AddConstraint(
            model_name='chitietgiohang',
            constraint=models.CheckConstraint(condition=models.Q(('so_luong__gt', 0)), name='CK_ChiTietGioHang_so_luong'),
        ),
        migrations.AddConstraint(
            model_name='chitietdonhang',
            constraint=models.UniqueConstraint(fields=('don_hang', 'san_pham'), name='UQ_ChiTietDonHang_don_va_sku'),
        ),
        migrations.AddConstraint(
            model_name='chitietdonhang',
            constraint=models.CheckConstraint(condition=models.Q(('don_gia_ban_dau__gte', 0), ('so_luong__gt', 0)), name='CK_ChiTietDonHang_so_luong_va_gia'),
        ),
        migrations.AddConstraint(
            model_name='chitietdonhang',
            constraint=models.CheckConstraint(condition=models.Q(('so_luong_dang_giu__gte', 0), ('so_luong_dang_giu__lte', models.F('so_luong'))), name='CK_ChiTietDonHang_so_luong_giu'),
        ),
        migrations.AddConstraint(
            model_name='chitietdonhang',
            constraint=models.CheckConstraint(condition=models.Q(('tien_giam__gte', 0), ('tien_giam__lte', django.db.models.expressions.CombinedExpression(models.F('so_luong'), '*', models.F('don_gia_ban_dau')))), name='CK_ChiTietDonHang_tien_giam'),
        ),
        migrations.AddConstraint(
            model_name='anhsanpham',
            constraint=models.CheckConstraint(condition=models.Q(('thu_tu__gt', 0)), name='CK_AnhSanPham_thu_tu'),
        ),
        migrations.AddConstraint(
            model_name='phieuxacthuc',
            constraint=models.CheckConstraint(condition=models.Q(('muc_dich__in', ('DANG_KY', 'DAT_LAI_MAT_KHAU'))), name='CK_PhieuXacThuc_muc_dich'),
        ),
        migrations.AddConstraint(
            model_name='phieuxacthuc',
            constraint=models.CheckConstraint(condition=models.Q(('het_han_luc__gt', models.F('tao_luc')), ('so_lan_sai__lte', 10)), name='CK_PhieuXacThuc_han_va_so_lan_sai'),
        ),
        migrations.AddConstraint(
            model_name='congviec',
            constraint=models.CheckConstraint(condition=models.Q(('den_han_luc__gte', models.F('tao_luc'))), name='CK_CongViec_den_han'),
        ),
        migrations.AddConstraint(
            model_name='congviec',
            constraint=models.CheckConstraint(condition=models.Q(('trang_thai__in', ('CHUA_THUC_HIEN', 'DANG_THUC_HIEN', 'HOAN_THANH', 'DA_HUY'))), name='CK_CongViec_trang_thai'),
        ),
        migrations.AddConstraint(
            model_name='biendongkho',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('chenh_lech__gt', 0), ('loai__in', ('NHAP', 'NHAN_HANG_HOAN'))), models.Q(('chenh_lech__lt', 0), ('loai', 'XUAT')), models.Q(('loai', 'DIEU_CHINH'), models.Q(('chenh_lech', 0), _negated=True)), _connector='OR'), name='CK_BienDongKho_loai_va_chenh_lech'),
        ),
        migrations.AddConstraint(
            model_name='thanhtoan',
            constraint=models.CheckConstraint(condition=models.Q(('so_tien__gt', 0), ('trang_thai__in', ('KHOI_TAO', 'CHO_KET_QUA', 'DANG_DOI_SOAT', 'THANH_CONG', 'THAT_BAI', 'HET_HAN'))), name='CK_ThanhToan_so_tien_va_trang_thai'),
        ),
        migrations.AddConstraint(
            model_name='thanhtoan',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(models.Q(('trang_thai', 'THANH_CONG'), _negated=True), ('thanh_toan_luc__isnull', False), _connector='OR'), models.Q(('het_han_luc__isnull', True), ('het_han_luc__gte', models.F('tao_luc')), _connector='OR')), name='CK_ThanhToan_thoi_diem'),
        ),
        migrations.AddConstraint(
            model_name='thanhtoan',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('du_lieu_dieu_huong__isnull', True), ('het_han_luc__isnull', True), ('khoa_chong_trung__isnull', True), ('ma_giao_dich_doi_tac__isnull', False), ('nguoi_xac_nhan__isnull', False), ('nha_cung_cap__isnull', True), ('phuong_thuc', 'COD'), ('thanh_toan_luc__isnull', False), ('trang_thai', 'THANH_CONG')), models.Q(('khoa_chong_trung__isnull', False), ('nguoi_xac_nhan__isnull', True), ('nha_cung_cap__isnull', False), ('phuong_thuc__in', ('VI_DIEN_TU', 'THE'))), _connector='OR'), name='CK_ThanhToan_phuong_thuc'),
        ),
        migrations.AddConstraint(
            model_name='thanhtoan',
            constraint=models.UniqueConstraint(condition=models.Q(('trang_thai__in', ('KHOI_TAO', 'CHO_KET_QUA', 'DANG_DOI_SOAT', 'THANH_CONG'))), fields=('don_hang',), name='UX_ThanhToan_don_dang_thu'),
        ),
        migrations.AddConstraint(
            model_name='thanhtoan',
            constraint=models.UniqueConstraint(condition=models.Q(('ma_giao_dich_doi_tac__isnull', False), ('nha_cung_cap__isnull', False)), fields=('nha_cung_cap', 'ma_giao_dich_doi_tac'), name='UX_ThanhToan_giao_dich_doi_tac'),
        ),
        migrations.AddConstraint(
            model_name='thanhtoan',
            constraint=models.UniqueConstraint(condition=models.Q(('phuong_thuc', 'COD')), fields=('ma_giao_dich_doi_tac',), name='UX_ThanhToan_bien_nhan_cod'),
        ),
        migrations.AddConstraint(
            model_name='thanhtoan',
            constraint=models.UniqueConstraint(condition=models.Q(('khoa_chong_trung__isnull', False)), fields=('khoa_chong_trung',), name='UX_ThanhToan_khoa_chong_trung'),
        ),
        migrations.AddConstraint(
            model_name='thongtincanhan',
            constraint=models.CheckConstraint(condition=models.Q(('loai_ho_so__in', ('CA_NHAN', 'GIAO_NHAN', 'HO_TRO')), ('ho_ten__isnull', False), django.db.models.lookups.GreaterThan(django.db.models.functions.text.Length(django.db.models.functions.text.Trim('ho_ten')), 0)), name='CK_ThongTinCaNhan_loai_va_ho_ten'),
        ),
        migrations.AddConstraint(
            model_name='thongtincanhan',
            constraint=models.CheckConstraint(condition=models.Q(('loai_ho_so', 'CA_NHAN'), models.Q(('anh_dai_dien_url__isnull', True), ('ngay_sinh__isnull', True)), _connector='OR'), name='CK_ThongTinCaNhan_thuoc_tinh_ca_nhan'),
        ),
        migrations.AddConstraint(
            model_name='thongtincanhan',
            constraint=models.CheckConstraint(condition=models.Q(('loai_ho_so', 'HO_TRO'), ('tai_khoan__isnull', False), _connector='OR'), name='CK_ThongTinCaNhan_chu_ho_so'),
        ),
        migrations.AddConstraint(
            model_name='thongtincanhan',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('loai_ho_so', 'GIAO_NHAN'), _negated=True), models.Q(('dia_chi__isnull', False), django.db.models.lookups.GreaterThan(django.db.models.functions.text.Length(django.db.models.functions.text.Trim('dia_chi')), 0), ('so_dien_thoai_lien_he__isnull', False), django.db.models.lookups.GreaterThan(django.db.models.functions.text.Length(django.db.models.functions.text.Trim('so_dien_thoai_lien_he')), 0)), _connector='OR'), name='CK_ThongTinCaNhan_giao_nhan'),
        ),
        migrations.AddConstraint(
            model_name='thongtincanhan',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('loai_ho_so', 'HO_TRO'), _negated=True), models.Q(('email_lien_he__isnull', False), django.db.models.lookups.GreaterThan(django.db.models.functions.text.Length(django.db.models.functions.text.Trim('email_lien_he')), 0)), models.Q(('so_dien_thoai_lien_he__isnull', False), django.db.models.lookups.GreaterThan(django.db.models.functions.text.Length(django.db.models.functions.text.Trim('so_dien_thoai_lien_he')), 0)), _connector='OR'), name='CK_ThongTinCaNhan_ho_tro'),
        ),
        migrations.AddConstraint(
            model_name='thongtincanhan',
            constraint=models.CheckConstraint(condition=models.Q(('ngung_su_dung_luc__isnull', True), ('ngung_su_dung_luc__gte', models.F('tao_luc')), _connector='OR'), name='CK_ThongTinCaNhan_ngung_su_dung'),
        ),
        migrations.AddConstraint(
            model_name='thongtincanhan',
            constraint=models.CheckConstraint(condition=models.Q(('la_mac_dinh', False), models.Q(('loai_ho_so', 'GIAO_NHAN'), ('ngung_su_dung_luc__isnull', True)), _connector='OR'), name='CK_ThongTinCaNhan_mac_dinh_dang_dung'),
        ),
        migrations.AddConstraint(
            model_name='thongtincanhan',
            constraint=models.UniqueConstraint(condition=models.Q(('loai_ho_so', 'CA_NHAN'), ('ngung_su_dung_luc__isnull', True)), fields=('tai_khoan',), name='UX_ThongTinCaNhan_ca_nhan_hien_hanh'),
        ),
        migrations.AddConstraint(
            model_name='thongtincanhan',
            constraint=models.UniqueConstraint(condition=models.Q(('la_mac_dinh', True), ('loai_ho_so', 'GIAO_NHAN'), ('ngung_su_dung_luc__isnull', True)), fields=('tai_khoan',), name='UX_ThongTinCaNhan_giao_nhan_mac_dinh'),
        ),
        migrations.AddConstraint(
            model_name='donhang',
            constraint=models.CheckConstraint(condition=models.Q(('kenh_thanh_toan__in', ('COD', 'TRUC_TUYEN')), ('phi_van_chuyen__gte', 0)), name='CK_DonHang_phi_va_kenh_thanh_toan'),
        ),
        migrations.AddConstraint(
            model_name='yeucauhotro',
            constraint=models.CheckConstraint(condition=models.Q(('loai__in', ('TU_VAN', 'KHIEU_NAI', 'GOP_Y')), models.Q(('don_hang__isnull', False), ('loai', 'HOAN_TIEN')), _connector='OR'), name='CK_YeuCauHoTro_loai_va_don_hang'),
        ),
        migrations.AddConstraint(
            model_name='yeucauhotro',
            constraint=models.CheckConstraint(condition=models.Q(('trang_thai__in', ('CHO_XU_LY', 'DANG_XU_LY', 'DA_XU_LY', 'CHUYEN_CAP_TREN'))), name='CK_YeuCauHoTro_trang_thai'),
        ),
        migrations.AddConstraint(
            model_name='traodoihotro',
            constraint=models.CheckConstraint(condition=models.Q(('ben_gui', 'KHACH_GUI'), models.Q(('ben_gui', 'NOI_BO_GUI'), ('tai_khoan__isnull', False)), _connector='OR'), name='CK_TraoDoiHoTro_ben_gui'),
        ),
        migrations.AddConstraint(
            model_name='traodoihotro',
            constraint=models.CheckConstraint(condition=models.Q(('trang_thai_gui__in', ('CHO_GUI', 'DA_GUI', 'THAT_BAI'))), name='CK_TraoDoiHoTro_trang_thai_gui'),
        ),
        migrations.AddConstraint(
            model_name='yeucauhuydon',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('tai_khoan__isnull', True), ('trang_thai', 'CHO_XU_LY'), ('xu_ly_luc__isnull', True)), models.Q(('tai_khoan__isnull', False), ('trang_thai__in', ('CHAP_NHAN', 'TU_CHOI')), ('xu_ly_luc__isnull', False)), _connector='OR'), name='CK_YeuCauHuyDon_quyet_dinh'),
        ),
        migrations.AddConstraint(
            model_name='yeucauhuydon',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('trang_thai', 'TU_CHOI'), _negated=True), models.Q(('ly_do_tu_choi__isnull', False), django.db.models.lookups.GreaterThan(django.db.models.functions.text.Length(django.db.models.functions.text.Trim('ly_do_tu_choi')), 0)), _connector='OR'), name='CK_YeuCauHuyDon_ly_do_tu_choi'),
        ),
        migrations.AddConstraint(
            model_name='yeucauhuydon',
            constraint=models.UniqueConstraint(condition=models.Q(('trang_thai', 'CHO_XU_LY')), fields=('don_hang',), name='UX_YeuCauHuyDon_cho_xu_ly'),
        ),
    ]

