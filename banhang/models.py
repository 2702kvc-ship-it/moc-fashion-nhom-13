from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Length, Trim
from django.db.models.lookups import GreaterThan

from .fields import (
    DateTime3Field,
    RowVersionField,
    TinyIntegerField,
    UniqueIdentifierField,
    VarCharField,
    utc_timestamp,
)


def co_noi_dung(field_name):
    # Kiểm tra IS NOT NULL riêng vì CHECK của SQL Server chấp nhận UNKNOWN.
    return Q(**{f"{field_name}__isnull": False}) & GreaterThan(Length(Trim(field_name)), 0)


class TaiKhoan(models.Model):
    tai_khoan_id = models.BigAutoField(primary_key=True)
    email = VarCharField(max_length=254, unique=True)
    so_dien_thoai = VarCharField(max_length=20, unique=True)
    mat_khau_bam = VarCharField(max_length=255)
    vai_tro = VarCharField(max_length=30, default="KHACH_HANG", db_default="KHACH_HANG")
    trang_thai = VarCharField(max_length=30, default="CHO_XAC_NHAN", db_default="CHO_XAC_NHAN")
    tao_luc = utc_timestamp()

    class Meta:
        db_table = "TaiKhoan"
        constraints = [
            models.CheckConstraint(
                condition=Q(vai_tro__in=("KHACH_HANG", "NHAN_VIEN", "ADMIN", "QUAN_LY")),
                name="CK_TaiKhoan_vai_tro",
            ),
            models.CheckConstraint(
                condition=Q(trang_thai__in=("CHO_XAC_NHAN", "HOAT_DONG", "KHOA", "VO_HIEU")),
                name="CK_TaiKhoan_trang_thai",
            ),
        ]


class PhieuXacThuc(models.Model):
    phieu_xac_thuc_id = models.BigAutoField(primary_key=True)
    tai_khoan = models.ForeignKey(TaiKhoan, on_delete=models.PROTECT)
    muc_dich = VarCharField(max_length=30)
    otp_bam = models.BinaryField(max_length=64)
    tao_luc = utc_timestamp()
    het_han_luc = DateTime3Field()
    dung_luc = DateTime3Field(null=True, blank=True)
    so_lan_sai = TinyIntegerField(default=0, db_default=0)

    class Meta:
        db_table = "PhieuXacThuc"
        constraints = [
            models.CheckConstraint(
                condition=Q(muc_dich__in=("DANG_KY", "DAT_LAI_MAT_KHAU")),
                name="CK_PhieuXacThuc_muc_dich",
            ),
            models.CheckConstraint(
                condition=Q(het_han_luc__gt=F("tao_luc"), so_lan_sai__lte=10),
                name="CK_PhieuXacThuc_han_va_so_lan_sai",
            ),
        ]


class ThongTinCaNhan(models.Model):
    thong_tin_ca_nhan_id = models.BigAutoField(primary_key=True)
    tai_khoan = models.ForeignKey(TaiKhoan, on_delete=models.PROTECT, null=True, blank=True)
    loai_ho_so = VarCharField(max_length=30)
    ho_ten = models.CharField(max_length=150)
    ngay_sinh = models.DateField(null=True, blank=True)
    dia_chi = models.CharField(max_length=500, null=True, blank=True)
    anh_dai_dien_url = models.CharField(max_length=1000, null=True, blank=True)
    email_lien_he = VarCharField(max_length=254, null=True, blank=True)
    so_dien_thoai_lien_he = VarCharField(max_length=20, null=True, blank=True)
    la_mac_dinh = models.BooleanField(default=False, db_default=False)
    tao_luc = utc_timestamp()
    ngung_su_dung_luc = DateTime3Field(null=True, blank=True)

    class Meta:
        db_table = "ThongTinCaNhan"
        constraints = [
            models.CheckConstraint(
                condition=Q(loai_ho_so__in=("CA_NHAN", "GIAO_NHAN", "HO_TRO")) & co_noi_dung("ho_ten"),
                name="CK_ThongTinCaNhan_loai_va_ho_ten",
            ),
            models.CheckConstraint(
                condition=Q(loai_ho_so="CA_NHAN") | Q(ngay_sinh__isnull=True, anh_dai_dien_url__isnull=True),
                name="CK_ThongTinCaNhan_thuoc_tinh_ca_nhan",
            ),
            models.CheckConstraint(
                condition=Q(loai_ho_so="HO_TRO") | Q(tai_khoan__isnull=False),
                name="CK_ThongTinCaNhan_chu_ho_so",
            ),
            models.CheckConstraint(
                condition=~Q(loai_ho_so="GIAO_NHAN")
                | (co_noi_dung("dia_chi") & co_noi_dung("so_dien_thoai_lien_he")),
                name="CK_ThongTinCaNhan_giao_nhan",
            ),
            models.CheckConstraint(
                condition=~Q(loai_ho_so="HO_TRO")
                | co_noi_dung("email_lien_he")
                | co_noi_dung("so_dien_thoai_lien_he"),
                name="CK_ThongTinCaNhan_ho_tro",
            ),
            models.CheckConstraint(
                condition=Q(ngung_su_dung_luc__isnull=True) | Q(ngung_su_dung_luc__gte=F("tao_luc")),
                name="CK_ThongTinCaNhan_ngung_su_dung",
            ),
            models.CheckConstraint(
                condition=Q(la_mac_dinh=False) | Q(loai_ho_so="GIAO_NHAN", ngung_su_dung_luc__isnull=True),
                name="CK_ThongTinCaNhan_mac_dinh_dang_dung",
            ),
            models.UniqueConstraint(
                fields=("tai_khoan",),
                condition=Q(loai_ho_so="CA_NHAN", ngung_su_dung_luc__isnull=True),
                name="UX_ThongTinCaNhan_ca_nhan_hien_hanh",
            ),
            models.UniqueConstraint(
                fields=("tai_khoan",),
                condition=Q(loai_ho_so="GIAO_NHAN", la_mac_dinh=True, ngung_su_dung_luc__isnull=True),
                name="UX_ThongTinCaNhan_giao_nhan_mac_dinh",
            ),
        ]


class CongViec(models.Model):
    cong_viec_id = models.BigAutoField(primary_key=True)
    ten_cong_viec = models.CharField(max_length=200)
    noi_dung = models.TextField()
    nguoi_tao = models.ForeignKey(TaiKhoan, on_delete=models.PROTECT, related_name="cong_viec_da_tao")
    nguoi_duoc_giao = models.ForeignKey(TaiKhoan, on_delete=models.PROTECT, related_name="cong_viec_duoc_giao")
    tao_luc = utc_timestamp()
    den_han_luc = DateTime3Field()
    trang_thai = VarCharField(max_length=30, default="CHUA_THUC_HIEN", db_default="CHUA_THUC_HIEN")
    phien_ban = RowVersionField()

    class Meta:
        db_table = "CongViec"
        constraints = [
            models.CheckConstraint(
                condition=Q(den_han_luc__gte=F("tao_luc")),
                name="CK_CongViec_den_han",
            ),
            models.CheckConstraint(
                condition=Q(trang_thai__in=("CHUA_THUC_HIEN", "DANG_THUC_HIEN", "HOAN_THANH", "DA_HUY")),
                name="CK_CongViec_trang_thai",
            ),
        ]


class DanhMuc(models.Model):
    danh_muc_id = models.BigAutoField(primary_key=True)
    ten_danh_muc = models.CharField(max_length=150)
    mo_ta = models.CharField(max_length=1000, null=True, blank=True)
    dang_hoat_dong = models.BooleanField(default=True, db_default=True)

    class Meta:
        db_table = "DanhMuc"


class KhuyenMai(models.Model):
    khuyen_mai_id = models.BigAutoField(primary_key=True)
    ten_chuong_trinh = models.CharField(max_length=200)
    ma_giam_gia = VarCharField(max_length=50, null=True, blank=True)
    hinh_thuc = VarCharField(max_length=30)
    gia_tri_giam = models.DecimalField(max_digits=19, decimal_places=2)
    bat_dau_luc = DateTime3Field()
    ket_thuc_luc = DateTime3Field()
    gia_tri_don_toi_thieu = models.DecimalField(max_digits=19, decimal_places=2, default=0, db_default=0)
    muc_giam_toi_da = models.DecimalField(max_digits=19, decimal_places=2, null=True, blank=True)
    gioi_han_luot_dung = models.IntegerField(null=True, blank=True)
    so_luot_da_dung = models.IntegerField(default=0, db_default=0)
    trang_thai = VarCharField(max_length=30, default="NHAP", db_default="NHAP")

    class Meta:
        db_table = "KhuyenMai"
        constraints = [
            models.CheckConstraint(
                condition=Q(gia_tri_giam__gt=0)
                & (Q(hinh_thuc="SO_TIEN") | Q(hinh_thuc="PHAN_TRAM", gia_tri_giam__lte=100)),
                name="CK_KhuyenMai_hinh_thuc_va_gia_tri",
            ),
            models.CheckConstraint(
                condition=Q(ket_thuc_luc__gte=F("bat_dau_luc"), gia_tri_don_toi_thieu__gte=0)
                & (Q(muc_giam_toi_da__isnull=True) | Q(muc_giam_toi_da__gt=0)),
                name="CK_KhuyenMai_thoi_gian_va_nguong",
            ),
            models.CheckConstraint(
                condition=Q(so_luot_da_dung__gte=0)
                & (Q(gioi_han_luot_dung__isnull=True)
                   | Q(gioi_han_luot_dung__gt=0, so_luot_da_dung__lte=F("gioi_han_luot_dung"))),
                name="CK_KhuyenMai_luot_dung",
            ),
            models.CheckConstraint(
                condition=Q(trang_thai__in=("NHAP", "KICH_HOAT", "TAM_DUNG", "KET_THUC")),
                name="CK_KhuyenMai_trang_thai",
            ),
            models.UniqueConstraint(
                fields=("ma_giam_gia",),
                condition=Q(ma_giam_gia__isnull=False),
                name="UX_KhuyenMai_ma_giam_gia",
            ),
        ]


class SanPham(models.Model):
    san_pham_id = models.BigAutoField(primary_key=True)
    danh_muc = models.ForeignKey(DanhMuc, on_delete=models.PROTECT)
    ten_san_pham = models.CharField(max_length=250)
    thuong_hieu = models.CharField(max_length=100, null=True, blank=True)
    mo_ta = models.TextField(null=True, blank=True)
    trang_thai = VarCharField(max_length=30, default="DANG_BAN", db_default="DANG_BAN")
    tao_luc = utc_timestamp()
    phien_ban = RowVersionField()

    class Meta:
        db_table = "SanPham"
        constraints = [
            models.CheckConstraint(
                condition=Q(trang_thai__in=("DANG_BAN", "NGUNG_BAN")), name="CK_SanPham_trang_thai",
            ),
        ]


class BienTheSanPham(models.Model):
    bien_the_san_pham_id = models.BigAutoField(primary_key=True)
    san_pham = models.ForeignKey(SanPham, on_delete=models.PROTECT, related_name="bien_the")
    sku = VarCharField(max_length=30, unique=True)
    khuyen_mai = models.ForeignKey(KhuyenMai, on_delete=models.PROTECT, null=True, blank=True)
    mau_sac = models.CharField(max_length=80)
    kich_co = models.CharField(max_length=30)
    mo_ta = models.TextField(null=True, blank=True)
    gia_ban = models.DecimalField(max_digits=19, decimal_places=2)
    nguong_canh_bao = models.IntegerField(default=5, db_default=5)
    trang_thai = VarCharField(max_length=30, default="DANG_BAN", db_default="DANG_BAN")
    tao_luc = utc_timestamp()
    phien_ban = RowVersionField()

    @property
    def ten_hien_thi(self):
        return f"{self.san_pham.ten_san_pham} - {self.mau_sac} / {self.kich_co}"

    class Meta:
        db_table = "BienTheSanPham"
        constraints = [
            models.CheckConstraint(
                condition=Q(gia_ban__gte=0, nguong_canh_bao__gte=0, trang_thai__in=("DANG_BAN", "NGUNG_BAN")),
                name="CK_BienTheSanPham_gia_va_trang_thai",
            ),
            models.UniqueConstraint(
                fields=("san_pham", "mau_sac", "kich_co"), name="UQ_BienTheSanPham_mau_co",
            ),
            models.CheckConstraint(
                condition=co_noi_dung("mau_sac") & co_noi_dung("kich_co"),
                name="CK_BienTheSanPham_mau_co",
            ),
        ]


class AnhSanPham(models.Model):
    pk = models.CompositePrimaryKey("bien_the_san_pham_id", "thu_tu")
    bien_the_san_pham = models.ForeignKey(BienTheSanPham, on_delete=models.PROTECT)
    thu_tu = models.SmallIntegerField()
    url = models.CharField(max_length=1000)
    mo_ta_anh = models.CharField(max_length=250, null=True, blank=True)

    class Meta:
        db_table = "AnhSanPham"
        constraints = [
            models.CheckConstraint(condition=Q(thu_tu__gt=0), name="CK_AnhSanPham_thu_tu"),
        ]


class GioHang(models.Model):
    gio_hang_id = models.BigAutoField(primary_key=True)
    tai_khoan = models.OneToOneField(TaiKhoan, on_delete=models.PROTECT)
    cap_nhat_luc = utc_timestamp()

    class Meta:
        db_table = "GioHang"


class ChiTietGioHang(models.Model):
    pk = models.CompositePrimaryKey("gio_hang_id", "bien_the_san_pham_id")
    gio_hang = models.ForeignKey(GioHang, on_delete=models.PROTECT)
    bien_the_san_pham = models.ForeignKey(BienTheSanPham, on_delete=models.PROTECT)
    so_luong = models.IntegerField()
    da_chon = models.BooleanField(default=True, db_default=True)

    class Meta:
        db_table = "ChiTietGioHang"
        constraints = [
            models.CheckConstraint(condition=Q(so_luong__gt=0), name="CK_ChiTietGioHang_so_luong"),
        ]


class TrangThaiDonHang(models.Model):
    trang_thai_don_hang_id = VarCharField(max_length=30, primary_key=True)
    ten_trang_thai = models.CharField(max_length=100)

    class Meta:
        db_table = "TrangThaiDonHang"


class DonHang(models.Model):
    don_hang_id = models.BigAutoField(primary_key=True)
    ma_don_hang = VarCharField(max_length=30, unique=True)
    thong_tin_ca_nhan = models.ForeignKey(ThongTinCaNhan, on_delete=models.PROTECT)
    dat_luc = utc_timestamp()
    ghi_chu = models.CharField(max_length=1000, null=True, blank=True)
    phuong_thuc_van_chuyen = models.CharField(max_length=100)
    phi_van_chuyen = models.DecimalField(max_digits=19, decimal_places=2, default=0, db_default=0)
    kenh_thanh_toan = VarCharField(max_length=30)
    trang_thai_don_hang = models.ForeignKey(TrangThaiDonHang, on_delete=models.PROTECT)
    het_han_giu_hang_luc = DateTime3Field(null=True, blank=True)
    phien_ban = RowVersionField()

    class Meta:
        db_table = "DonHang"
        constraints = [
            models.CheckConstraint(
                condition=Q(phi_van_chuyen__gte=0, kenh_thanh_toan__in=("COD", "TRUC_TUYEN")),
                name="CK_DonHang_phi_va_kenh_thanh_toan",
            ),
        ]


class ChiTietDonHang(models.Model):
    chi_tiet_don_hang_id = models.BigAutoField(primary_key=True)
    don_hang = models.ForeignKey(DonHang, on_delete=models.PROTECT)
    bien_the_san_pham = models.ForeignKey(BienTheSanPham, on_delete=models.PROTECT)
    so_luong = models.IntegerField()
    don_gia_ban_dau = models.DecimalField(max_digits=19, decimal_places=2)
    tien_giam = models.DecimalField(max_digits=19, decimal_places=2, default=0, db_default=0)
    so_luong_dang_giu = models.IntegerField(default=0, db_default=0)

    class Meta:
        db_table = "ChiTietDonHang"
        constraints = [
            models.UniqueConstraint(fields=("don_hang", "bien_the_san_pham"), name="UQ_ChiTietDonHang_don_va_sku"),
            models.CheckConstraint(
                condition=Q(so_luong__gt=0, don_gia_ban_dau__gte=0),
                name="CK_ChiTietDonHang_so_luong_va_gia",
            ),
            models.CheckConstraint(
                condition=Q(so_luong_dang_giu__gte=0, so_luong_dang_giu__lte=F("so_luong")),
                name="CK_ChiTietDonHang_so_luong_giu",
            ),
            models.CheckConstraint(
                condition=Q(tien_giam__gte=0, tien_giam__lte=F("so_luong") * F("don_gia_ban_dau")),
                name="CK_ChiTietDonHang_tien_giam",
            ),
        ]


TRANG_THAI_DANG_THU = ("KHOI_TAO", "CHO_KET_QUA", "DANG_DOI_SOAT", "THANH_CONG")


class ThanhToan(models.Model):
    thanh_toan_id = models.BigAutoField(primary_key=True)
    don_hang = models.ForeignKey(DonHang, on_delete=models.PROTECT)
    phuong_thuc = VarCharField(max_length=30)
    nha_cung_cap = VarCharField(max_length=50, null=True, blank=True)
    so_tien = models.DecimalField(max_digits=19, decimal_places=2)
    trang_thai = VarCharField(max_length=30, default="KHOI_TAO", db_default="KHOI_TAO")
    ma_giao_dich_doi_tac = VarCharField(max_length=100, null=True, blank=True)
    khoa_chong_trung = UniqueIdentifierField(null=True, blank=True)
    du_lieu_dieu_huong = models.TextField(null=True, blank=True)
    tao_luc = utc_timestamp()
    het_han_luc = DateTime3Field(null=True, blank=True)
    thanh_toan_luc = DateTime3Field(null=True, blank=True)
    nguoi_xac_nhan = models.ForeignKey(TaiKhoan, on_delete=models.PROTECT, null=True, blank=True)

    class Meta:
        db_table = "ThanhToan"
        constraints = [
            models.CheckConstraint(
                condition=Q(so_tien__gt=0, trang_thai__in=(*TRANG_THAI_DANG_THU, "THAT_BAI", "HET_HAN")),
                name="CK_ThanhToan_so_tien_va_trang_thai",
            ),
            models.CheckConstraint(
                condition=(~Q(trang_thai="THANH_CONG") | Q(thanh_toan_luc__isnull=False))
                & (Q(het_han_luc__isnull=True) | Q(het_han_luc__gte=F("tao_luc"))),
                name="CK_ThanhToan_thoi_diem",
            ),
            models.CheckConstraint(
                condition=Q(
                    phuong_thuc="COD", trang_thai="THANH_CONG", thanh_toan_luc__isnull=False,
                    nguoi_xac_nhan__isnull=False, ma_giao_dich_doi_tac__isnull=False, nha_cung_cap__isnull=True,
                    khoa_chong_trung__isnull=True, du_lieu_dieu_huong__isnull=True, het_han_luc__isnull=True,
                ) | Q(
                    phuong_thuc__in=("VI_DIEN_TU", "THE"), nha_cung_cap__isnull=False,
                    khoa_chong_trung__isnull=False, nguoi_xac_nhan__isnull=True,
                ),
                name="CK_ThanhToan_phuong_thuc",
            ),
            models.UniqueConstraint(
                fields=("don_hang",),
                condition=Q(trang_thai__in=TRANG_THAI_DANG_THU),
                name="UX_ThanhToan_don_dang_thu",
            ),
            models.UniqueConstraint(
                fields=("nha_cung_cap", "ma_giao_dich_doi_tac"),
                condition=Q(nha_cung_cap__isnull=False, ma_giao_dich_doi_tac__isnull=False),
                name="UX_ThanhToan_giao_dich_doi_tac",
            ),
            models.UniqueConstraint(
                fields=("ma_giao_dich_doi_tac",),
                condition=Q(phuong_thuc="COD"),
                name="UX_ThanhToan_bien_nhan_cod",
            ),
            models.UniqueConstraint(
                fields=("khoa_chong_trung",),
                condition=Q(khoa_chong_trung__isnull=False),
                name="UX_ThanhToan_khoa_chong_trung",
            ),
        ]


class LichSuDonHang(models.Model):
    lich_su_don_hang_id = models.BigAutoField(primary_key=True)
    don_hang = models.ForeignKey(DonHang, on_delete=models.PROTECT)
    trang_thai_truoc = models.ForeignKey(
        TrangThaiDonHang, on_delete=models.PROTECT, related_name="su_kien_roi_trang_thai", null=True, blank=True,
    )
    trang_thai_sau = models.ForeignKey(
        TrangThaiDonHang, on_delete=models.PROTECT, related_name="su_kien_vao_trang_thai",
    )
    chuyen_trang_thai_luc = utc_timestamp()
    nguoi_thao_tac = models.ForeignKey(TaiKhoan, on_delete=models.PROTECT, null=True, blank=True)
    ghi_chu = models.CharField(max_length=1000, null=True, blank=True)

    class Meta:
        db_table = "LichSuDonHang"


class YeuCauHuyDon(models.Model):
    yeu_cau_huy_don_id = models.BigAutoField(primary_key=True)
    don_hang = models.ForeignKey(DonHang, on_delete=models.PROTECT)
    ly_do = models.CharField(max_length=1000)
    gui_luc = utc_timestamp()
    trang_thai = VarCharField(max_length=30, default="CHO_XU_LY", db_default="CHO_XU_LY")
    tai_khoan = models.ForeignKey(TaiKhoan, on_delete=models.PROTECT, null=True, blank=True)
    xu_ly_luc = DateTime3Field(null=True, blank=True)
    ly_do_tu_choi = models.CharField(max_length=1000, null=True, blank=True)

    class Meta:
        db_table = "YeuCauHuyDon"
        constraints = [
            models.CheckConstraint(
                condition=Q(trang_thai="CHO_XU_LY", tai_khoan__isnull=True, xu_ly_luc__isnull=True)
                | Q(trang_thai__in=("CHAP_NHAN", "TU_CHOI"), tai_khoan__isnull=False, xu_ly_luc__isnull=False),
                name="CK_YeuCauHuyDon_quyet_dinh",
            ),
            models.CheckConstraint(
                condition=~Q(trang_thai="TU_CHOI") | co_noi_dung("ly_do_tu_choi"),
                name="CK_YeuCauHuyDon_ly_do_tu_choi",
            ),
            models.UniqueConstraint(
                fields=("don_hang",),
                condition=Q(trang_thai="CHO_XU_LY"),
                name="UX_YeuCauHuyDon_cho_xu_ly",
            ),
        ]


class BienDongKho(models.Model):
    bien_dong_kho_id = models.BigAutoField(primary_key=True)
    bien_the_san_pham = models.ForeignKey(BienTheSanPham, on_delete=models.PROTECT)
    # Migration SQL tạo FK ghép (don_hang_id, bien_the_san_pham_id) đến ChiTietDonHang.
    don_hang_id = models.BigIntegerField(null=True, blank=True)
    loai = VarCharField(max_length=30)
    chenh_lech = models.IntegerField()
    ghi_so_luc = utc_timestamp()
    nguoi_thao_tac = models.ForeignKey(TaiKhoan, on_delete=models.PROTECT, null=True, blank=True)
    ly_do = models.CharField(max_length=1000)

    class Meta:
        db_table = "BienDongKho"
        constraints = [
            models.CheckConstraint(
                condition=Q(loai__in=("NHAP", "NHAN_HANG_HOAN"), chenh_lech__gt=0)
                | Q(loai="XUAT", chenh_lech__lt=0)
                | (Q(loai="DIEU_CHINH") & ~Q(chenh_lech=0)),
                name="CK_BienDongKho_loai_va_chenh_lech",
            ),
        ]


class YeuCauHoTro(models.Model):
    yeu_cau_ho_tro_id = models.BigAutoField(primary_key=True)
    thong_tin_ca_nhan = models.ForeignKey(ThongTinCaNhan, on_delete=models.PROTECT)
    loai = VarCharField(max_length=30)
    chu_de = models.CharField(max_length=200)
    noi_dung = models.TextField()
    gui_luc = utc_timestamp()
    trang_thai = VarCharField(max_length=30, default="CHO_XU_LY", db_default="CHO_XU_LY")
    nguoi_xu_ly = models.ForeignKey(TaiKhoan, on_delete=models.PROTECT, null=True, blank=True)
    don_hang = models.ForeignKey(DonHang, on_delete=models.PROTECT, null=True, blank=True)
    bien_the_san_pham = models.ForeignKey(BienTheSanPham, on_delete=models.PROTECT, null=True, blank=True)

    class Meta:
        db_table = "YeuCauHoTro"
        constraints = [
            models.CheckConstraint(
                condition=Q(loai__in=("TU_VAN", "KHIEU_NAI", "GOP_Y"))
                | Q(loai="HOAN_TIEN", don_hang__isnull=False),
                name="CK_YeuCauHoTro_loai_va_don_hang",
            ),
            models.CheckConstraint(
                condition=Q(trang_thai__in=("CHO_XU_LY", "DANG_XU_LY", "DA_XU_LY", "CHUYEN_CAP_TREN")),
                name="CK_YeuCauHoTro_trang_thai",
            ),
        ]


class TraoDoiHoTro(models.Model):
    trao_doi_ho_tro_id = models.BigAutoField(primary_key=True)
    yeu_cau_ho_tro = models.ForeignKey(YeuCauHoTro, on_delete=models.PROTECT)
    noi_dung = models.TextField()
    tao_luc = utc_timestamp()
    ben_gui = VarCharField(max_length=30)
    tai_khoan = models.ForeignKey(TaiKhoan, on_delete=models.PROTECT, null=True, blank=True)
    trang_thai_gui = VarCharField(max_length=30, default="CHO_GUI", db_default="CHO_GUI")

    class Meta:
        db_table = "TraoDoiHoTro"
        constraints = [
            models.CheckConstraint(
                condition=Q(ben_gui="KHACH_GUI") | Q(ben_gui="NOI_BO_GUI", tai_khoan__isnull=False),
                name="CK_TraoDoiHoTro_ben_gui",
            ),
            models.CheckConstraint(
                condition=Q(trang_thai_gui__in=("CHO_GUI", "DA_GUI", "THAT_BAI")),
                name="CK_TraoDoiHoTro_trang_thai_gui",
            ),
        ]


class DanhGia(models.Model):
    danh_gia_id = models.BigAutoField(primary_key=True)
    chi_tiet_don_hang = models.OneToOneField(ChiTietDonHang, on_delete=models.PROTECT)
    so_sao = TinyIntegerField()
    noi_dung = models.CharField(max_length=2000)
    tao_luc = utc_timestamp()
    cap_nhat_luc = DateTime3Field(null=True, blank=True)
    trang_thai = VarCharField(max_length=30, default="HIEN_THI", db_default="HIEN_THI")

    class Meta:
        db_table = "DanhGia"
        constraints = [
            models.CheckConstraint(
                condition=Q(so_sao__range=(1, 5), trang_thai__in=("HIEN_THI", "DA_AN")),
                name="CK_DanhGia_so_sao_va_trang_thai",
            ),
        ]


class AnhDanhGia(models.Model):
    pk = models.CompositePrimaryKey("danh_gia_id", "thu_tu")
    danh_gia = models.ForeignKey(DanhGia, on_delete=models.PROTECT)
    thu_tu = models.SmallIntegerField()
    url = models.CharField(max_length=1000)
    mo_ta_anh = models.CharField(max_length=250, null=True, blank=True)

    class Meta:
        db_table = "AnhDanhGia"
        constraints = [
            models.CheckConstraint(condition=Q(thu_tu__gt=0), name="CK_AnhDanhGia_thu_tu"),
        ]


class HoiThoai(models.Model):
    hoi_thoai_id = models.BigAutoField(primary_key=True)
    khach_hang = models.OneToOneField(TaiKhoan, on_delete=models.PROTECT, related_name="hoi_thoai")
    cap_nhat_luc = utc_timestamp()

    class Meta:
        db_table = "HoiThoai"
        indexes = [models.Index(fields=["-cap_nhat_luc", "-hoi_thoai_id"], name="IX_HoiThoai_cap_nhat")]


class TinNhan(models.Model):
    tin_nhan_id = models.BigAutoField(primary_key=True)
    hoi_thoai = models.ForeignKey(HoiThoai, on_delete=models.PROTECT, related_name="tin_nhan")
    nguoi_gui = models.ForeignKey(TaiKhoan, on_delete=models.PROTECT, related_name="tin_nhan_da_gui")
    noi_dung = models.CharField(max_length=2000, blank=True, default="")
    anh = models.BinaryField(null=True, blank=True)
    gui_luc = utc_timestamp()

    class Meta:
        db_table = "TinNhan"
        indexes = [models.Index(fields=["hoi_thoai", "tin_nhan_id"], name="IX_TinNhan_hoi_thoai")]
        constraints = [
            models.CheckConstraint(condition=co_noi_dung("noi_dung") | Q(anh__isnull=False),
                                   name="CK_TinNhan_noi_dung_hoac_anh"),
        ]


class ThongBao(models.Model):
    thong_bao_id = models.BigAutoField(primary_key=True)
    tai_khoan = models.ForeignKey(TaiKhoan, on_delete=models.CASCADE, related_name="thong_bao")
    tieu_de = models.CharField(max_length=200)
    noi_dung = models.CharField(max_length=500)
    duong_dan = models.CharField(max_length=200)
    tao_luc = utc_timestamp()
    da_doc_luc = DateTime3Field(null=True, blank=True)

    class Meta:
        db_table = "ThongBao"
        indexes = [
            models.Index(fields=["tai_khoan", "-thong_bao_id"], name="IX_ThongBao_moi_nhat"),
            models.Index(fields=["tai_khoan", "da_doc_luc", "thong_bao_id"], name="IX_ThongBao_chua_doc"),
        ]


