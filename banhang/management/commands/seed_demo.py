from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from random import Random
from uuid import UUID

from django.contrib.auth.hashers import make_password
from django.contrib.staticfiles.storage import staticfiles_storage
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.models import Count
from django.utils import timezone

from banhang.models import (
    AnhDanhGia, AnhSanPham, BienDongKho, ChiTietDonHang, ChiTietGioHang, CongViec,
    DanhGia, DanhMuc, DonHang, GioHang, KhuyenMai, LichSuDonHang, PhieuXacThuc,
    BienTheSanPham, SanPham, TaiKhoan, ThanhToan, ThongTinCaNhan, TraoDoiHoTro, TrangThaiDonHang,
    YeuCauHoTro, YeuCauHuyDon,
)

from ..demo_catalog import (
    CATALOG, CHU_DE_GOP_Y, CHU_DE_KHIEU_NAI, CHU_DE_TU_VAN, CHU_DE_UU_DAI,
    HO, NHAN_XET, TEN, TEN_DEM, TINH_THANH,
)


EMAIL_DOMAIN = "@mocfashion-demo.example"
SKU_PREFIX = "MFDEMO-S"
ORDER_PREFIX = "MFDEMO-D"
PROMO_PREFIX = "MOCDEMO-"
DELIVERED = {"GIAO_THANH_CONG", "HOAN_THANH"}
SHIPPED = DELIVERED | {"DANG_GIAO", "GIAO_THAT_BAI"}
HOLDING = {"CHO_THANH_TOAN", "CHO_XAC_NHAN", "DANG_XU_LY"}
ORDER_STATES = (
    "HOAN_THANH", "GIAO_THANH_CONG", "GIAO_THAT_BAI", "DANG_GIAO", "DANG_XU_LY",
    "CHO_XAC_NHAN", "CHO_THANH_TOAN", "DA_HUY", "HET_HAN",
)
ORDER_WEIGHTS = (49, 9, 4, 9, 7, 5, 7, 6, 4)


class Command(BaseCommand):
    help = "Thêm dữ liệu hư cấu Mộc Fashion. Có thể chạy lại mà không tạo bản ghi trùng."

    def add_arguments(self, parser):
        parser.add_argument("--catalog-images", type=Path, help="Dùng màu theo danh sách ảnh của 240 SKU mẫu.")

    def handle(self, *args, **options):
        if connection.vendor != "microsoft":
            raise CommandError("Hãy chạy với --settings=config.settings_sqlserver.")

        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("""
                    DECLARE @ket_qua int;
                    EXEC @ket_qua = sys.sp_getapplock
                        @Resource=N'MocFashion.seed_demo', @LockMode='Exclusive',
                        @LockOwner='Transaction', @LockTimeout=10000;
                    IF @ket_qua < 0 THROW 51000, 'Could not acquire seed_demo lock.', 1;
                """)
            accounts = TaiKhoan.objects.filter(email__endswith=EMAIL_DOMAIN)
            products = BienTheSanPham.objects.filter(sku__startswith=SKU_PREFIX)
            promotions = KhuyenMai.objects.filter(ma_giam_gia__startswith=PROMO_PREFIX)
            orders = DonHang.objects.filter(ma_don_hang__startswith=ORDER_PREFIX)
            roles = dict(accounts.values("vai_tro").annotate(count=Count("pk")).values_list("vai_tro", "count"))
            expected = {"KHACH_HANG": 300, "NHAN_VIEN": 30, "QUAN_LY": 3, "ADMIN": 2}
            if roles or products.exists() or promotions.exists() or orders.exists():
                if roles != expected or products.count() != 240 or promotions.count() != 80 or not orders.exists():
                    raise CommandError("Mã dành cho dữ liệu mẫu đã được dùng hoặc bộ mẫu đã thay đổi.")
                message = "Bộ dữ liệu mẫu đã có."
            else:
                if TrangThaiDonHang.objects.filter(pk__in=ORDER_STATES).count() != len(ORDER_STATES):
                    raise CommandError("Chạy migrate để nạp đủ danh mục trạng thái đơn trước.")
                DemoData(catalog_images=options["catalog_images"]).create()
                message = "Đã tạo dữ liệu mẫu."
            summary = (
                f"Khách hàng: {accounts.filter(vai_tro='KHACH_HANG').count()}, "
                f"nhân viên: {accounts.filter(vai_tro='NHAN_VIEN').count()}, "
                f"mẫu sản phẩm: {products.values('san_pham_id').distinct().count()}, "
                f"SKU: {products.count()}, mã giảm giá: {promotions.count()}, "
                f"đơn hàng: {orders.count()}, giao dịch: {ThanhToan.objects.filter(don_hang__in=orders).count()}."
            )
        self.stdout.write(self.style.SUCCESS(message))
        self.stdout.write(summary)


class DemoData:
    def __init__(self, catalog_images=None):
        self.rng = Random(130021)
        self.now = timezone.now().replace(microsecond=0)
        self.catalog_images = {}
        if catalog_images is not None:
            from .enrich_demo_catalog import asset_rows

            self.catalog_images = asset_rows(catalog_images)
            expected = {f"{SKU_PREFIX}{index:04d}" for index in range(1, 241)}
            if self.catalog_images.keys() != expected:
                raise CommandError("Cần danh sách ảnh cho đúng 240 SKU mẫu.")

    @staticmethod
    def insert(model, rows):
        model.objects.bulk_create(rows, batch_size=80)

    def create(self):
        self.create_accounts()
        self.create_catalog()
        self.create_carts()
        self.create_orders()
        self.create_stock()
        self.create_reviews()
        self.create_support()
        self.create_tasks()

    def person_name(self):
        return f"{self.rng.choice(HO)} {self.rng.choice(TEN_DEM)} {self.rng.choice(TEN)}"

    def create_accounts(self):
        accounts, names = [], {}
        for label, role, count in (
            ("khach", "KHACH_HANG", 300), ("nv", "NHAN_VIEN", 30),
            ("ql", "QUAN_LY", 3), ("admin", "ADMIN", 2),
        ):
            for i in range(1, count + 1):
                email = f"{label}{i:03d}{EMAIL_DOMAIN}"
                status = "HOAT_DONG"
                if role == "KHACH_HANG" and i % 31 == 0:
                    status = "CHO_XAC_NHAN"
                elif role == "KHACH_HANG" and i % 67 == 0:
                    status = "KHOA"
                names[email] = self.person_name()
                accounts.append(TaiKhoan(
                    email=email, so_dien_thoai=f"00013{len(accounts) + 1:06d}",
                    mat_khau_bam=make_password(None), vai_tro=role, trang_thai=status,
                    tao_luc=self.now - timedelta(days=self.rng.randint(340, 690)),
                ))
        self.insert(TaiKhoan, accounts)

        saved = list(TaiKhoan.objects.filter(email__endswith=EMAIL_DOMAIN).order_by("email"))
        self.customers = [a for a in saved if a.vai_tro == "KHACH_HANG"]
        self.active_customers = [a for a in self.customers if a.trang_thai == "HOAT_DONG"]
        self.staff = [a for a in saved if a.vai_tro == "NHAN_VIEN"]
        self.managers = [a for a in saved if a.vai_tro == "QUAN_LY"]
        self.names = {a.pk: names[a.email] for a in saved}
        profiles, otp = [], []
        for a in saved:
            name, city = self.names[a.pk], self.rng.choice(TINH_THANH)
            profiles.append(ThongTinCaNhan(
                tai_khoan=a, loai_ho_so="CA_NHAN", ho_ten=name,
                ngay_sinh=date(self.rng.randint(1974, 2005), self.rng.randint(1, 12), self.rng.randint(1, 28)),
                dia_chi=f"Khu dân cư mẫu, {city}", tao_luc=a.tao_luc,
            ))
            if a.vai_tro != "KHACH_HANG":
                continue
            for slot in range(1 + (self.rng.random() < 0.28)):
                profiles.append(ThongTinCaNhan(
                    tai_khoan=a, loai_ho_so="GIAO_NHAN", ho_ten=name,
                    dia_chi=f"{self.rng.randint(1, 180)} đường Mẫu {slot + 1}, {city}",
                    so_dien_thoai_lien_he=a.so_dien_thoai, la_mac_dinh=slot == 0, tao_luc=a.tao_luc,
                ))
            otp.append(self.demo_otp(a, "DANG_KY", a.tao_luc, a.trang_thai != "CHO_XAC_NHAN"))
            if self.rng.random() < 0.22:
                issued = self.now - timedelta(days=self.rng.randint(5, 150))
                otp.append(self.demo_otp(a, "DAT_LAI_MAT_KHAU", issued, self.rng.random() < 0.8))
        self.insert(ThongTinCaNhan, profiles)
        self.insert(PhieuXacThuc, otp)
        self.addresses = defaultdict(list)
        for profile in ThongTinCaNhan.objects.filter(
            loai_ho_so="GIAO_NHAN", tai_khoan__email__endswith=EMAIL_DOMAIN,
        ).order_by("pk"):
            self.addresses[profile.tai_khoan_id].append(profile)

    def demo_otp(self, account, purpose, issued, used):
        material = f"{account.email}:{purpose}:{issued.isoformat()}".encode()
        return PhieuXacThuc(
            tai_khoan=account, muc_dich=purpose, otp_bam=sha256(material).digest(),
            tao_luc=issued, het_han_luc=issued + timedelta(minutes=5),
            dung_luc=issued + timedelta(minutes=2) if used else None,
            so_lan_sai=self.rng.randint(0, 2) if used else self.rng.randint(0, 5),
        )

    def create_catalog(self):
        rows = []
        for i in range(1, 81):
            status = "KICH_HOAT"
            begin = self.now - timedelta(days=self.rng.randint(110, 330))
            end = self.now + timedelta(days=self.rng.randint(15, 80))
            if 39 <= i <= 56:
                status, end = "KET_THUC", self.now - timedelta(days=self.rng.randint(5, 85))
            elif 57 <= i <= 64:
                status = "TAM_DUNG"
            elif i >= 65:
                status = "NHAP"
                begin = self.now + timedelta(days=self.rng.randint(5, 85))
                end = begin + timedelta(days=self.rng.randint(7, 40))
            percent = self.rng.random() < 0.68
            rows.append(KhuyenMai(
                ten_chuong_trinh=f"{CHU_DE_UU_DAI[(i - 1) % len(CHU_DE_UU_DAI)]} {i:02d}",
                ma_giam_gia=f"{PROMO_PREFIX}{i:03d}", hinh_thuc="PHAN_TRAM" if percent else "SO_TIEN",
                gia_tri_giam=self.rng.choice((5, 8, 10, 12, 15, 20, 25)) if percent
                else self.rng.randrange(20_000, 101_000, 5_000),
                bat_dau_luc=begin, ket_thuc_luc=end,
                gia_tri_don_toi_thieu=self.rng.choice((0, 0, 299_000, 399_000, 599_000)),
                muc_giam_toi_da=self.rng.choice((None, 100_000, 160_000)) if percent else None,
                gioi_han_luot_dung=self.rng.choice((None, None, 15, 30, 60, 100)), trang_thai=status,
            ))
        self.insert(KhuyenMai, rows)
        campaigns = list(KhuyenMai.objects.filter(ma_giam_gia__startswith=PROMO_PREFIX).order_by("ma_giam_gia"))
        weights = [3 if c.trang_thai == "KICH_HOAT" else 1 for c in campaigns]
        assignments = campaigns + self.rng.choices(campaigns, weights=weights, k=95) + [None] * 65
        self.rng.shuffle(assignments)

        products, images = [], {}
        for category, image, base_price, fabric, styles, colors in CATALOG:
            group, _ = DanhMuc.objects.get_or_create(
                ten_danh_muc=category, defaults={"mo_ta": f"Bộ sưu tập {category.lower()} của Mộc Fashion."},
            )
            for style in styles:
                price = base_price + self.rng.randrange(-40_000, 185_000, 10_000)
                parent = SanPham.objects.create(
                    danh_muc=group, ten_san_pham=style, thuong_hieu="MỘC Fashion",
                    mo_ta=f"{style}, chất liệu {fabric}.",
                    tao_luc=self.now - timedelta(days=self.rng.randint(325, 690)),
                )
                for color in self.rng.sample(colors, k=3):
                    i = len(products)
                    sku = f"{SKU_PREFIX}{i + 1:04d}"
                    if self.catalog_images:
                        _, _, image_product, image_color = self.catalog_images[sku]
                        if image_product != style or image_color not in colors:
                            raise CommandError(f"Mẫu hoặc màu của {sku} không hợp lệ trong danh sách ảnh.")
                        color = image_color
                    size = "Freesize" if image == 6 else self.rng.choice(("S", "M", "L", "XL"))
                    products.append(BienTheSanPham(
                        sku=sku, san_pham=parent, mau_sac=color, kich_co=size,
                        khuyen_mai=assignments[i], gia_ban=price,
                        mo_ta=f"{style}, chất liệu {fabric}. Màu {color.lower()}, cỡ {size}. Ảnh minh họa kiểu dáng.",
                        nguong_canh_bao=self.rng.randint(4, 10),
                        trang_thai="NGUNG_BAN" if i % 23 == 0 else "DANG_BAN",
                        tao_luc=self.now - timedelta(days=self.rng.randint(325, 690)),
                    ))
                    images[sku] = staticfiles_storage.url(f"img/p{image}.jpg")
        self.insert(BienTheSanPham, products)
        self.products = list(BienTheSanPham.objects.filter(
            sku__startswith=SKU_PREFIX,
        ).select_related("khuyen_mai", "san_pham").order_by("sku"))
        self.sellable = [p for p in self.products if p.trang_thai == "DANG_BAN"]
        self.image_urls = {p.pk: images[p.sku] for p in self.products}
        self.insert(AnhSanPham, [
            AnhSanPham(bien_the_san_pham=p, thu_tu=1, url=self.image_urls[p.pk], mo_ta_anh=f"Ảnh minh họa {p.ten_hien_thi}")
            for p in self.products
        ])


    def create_carts(self):
        customers = self.rng.sample(self.active_customers, k=240)
        self.insert(GioHang, [
            GioHang(tai_khoan=a, cap_nhat_luc=self.now - timedelta(hours=self.rng.randint(2, 500)))
            for a in customers
        ])
        carts = GioHang.objects.filter(tai_khoan__email__endswith=EMAIL_DOMAIN).order_by("tai_khoan_id")
        lines = []
        for cart in carts:
            size = self.rng.choices((0, 1, 2, 3, 4, 5), weights=(13, 31, 24, 17, 10, 5))[0]
            for product in self.rng.sample(self.sellable, k=size):
                lines.append(ChiTietGioHang(
                    gio_hang=cart, bien_the_san_pham=product, so_luong=self.rng.randint(1, 3),
                    da_chon=self.rng.random() < 0.77,
                ))
        self.insert(ChiTietGioHang, lines)

    def order_date(self, status):
        hours = {
            "CHO_XAC_NHAN": (1, 14), "DANG_XU_LY": (9, 55), "DANG_GIAO": (24, 95),
            "GIAO_THANH_CONG": (62, 115), "GIAO_THAT_BAI": (56, 2200),
            "HOAN_THANH": (122, 7200), "DA_HUY": (10, 4300), "HET_HAN": (3, 3600),
        }
        if status == "CHO_THANH_TOAN":
            return self.now - timedelta(minutes=self.rng.randint(18, 26))
        return self.now - timedelta(hours=self.rng.randint(*hours[status]), minutes=self.rng.randint(0, 59))

    def create_orders(self):
        orders, plans = [], {}
        for customer in self.active_customers:
            count = self.rng.choices((0, 1, 2, 4, 6, 9, 13), weights=(10, 12, 20, 26, 17, 10, 5))[0]
            for _ in range(count):
                status = self.rng.choices(ORDER_STATES, weights=ORDER_WEIGHTS)[0]
                placed = self.order_date(status)
                online = status in {"CHO_THANH_TOAN", "HET_HAN"} or self.rng.random() < 0.66
                code = f"{ORDER_PREFIX}{len(orders) + 1:05d}"
                orders.append(DonHang(
                    ma_don_hang=code, thong_tin_ca_nhan=self.rng.choice(self.addresses[customer.pk]),
                    dat_luc=placed, phuong_thuc_van_chuyen=self.rng.choice(("Giao tiêu chuẩn", "Giao nhanh")),
                    kenh_thanh_toan="TRUC_TUYEN" if online else "COD", trang_thai_don_hang_id=status,
                    het_han_giu_hang_luc=placed + timedelta(minutes=30)
                    if status in {"CHO_THANH_TOAN", "HET_HAN"} else None,
                ))
                plans[code] = (self.rng.choice(self.staff), online)
        self.insert(DonHang, orders)
        self.orders = list(DonHang.objects.filter(
            ma_don_hang__startswith=ORDER_PREFIX,
        ).select_related("thong_tin_ca_nhan").order_by("dat_luc", "pk"))

        details, history, payments, cancellations = [], [], [], []
        self.stock_events = defaultdict(list)
        self.held, self.coupon_uses = Counter(), Counter()
        self.paid_cancelled = []
        for order in self.orders:
            status, placed = order.trang_thai_don_hang_id, order.dat_luc
            staff, online = plans[order.ma_don_hang]
            paid = online and (
                status not in {"CHO_THANH_TOAN", "DA_HUY", "HET_HAN"}
                or (status == "DA_HUY" and self.rng.random() < 0.38)
            )
            if paid and status == "DA_HUY":
                self.paid_cancelled.append(order)

            items, total = self.order_items(order, staff)
            details.extend(items)
            history.extend(self.history_for(order, staff, online, paid))
            payments.extend(self.payments_for(order, staff, online, paid, total))
            if status == "DA_HUY":
                cancellations.append(YeuCauHuyDon(
                    don_hang=order, ly_do="Khách thay đổi nhu cầu mua hàng.",
                    gui_luc=placed + timedelta(hours=2), trang_thai="CHAP_NHAN",
                    tai_khoan=staff, xu_ly_luc=placed + timedelta(hours=4),
                ))
            elif status in {"CHO_XAC_NHAN", "DANG_XU_LY"} and self.rng.random() < 0.18:
                cancellations.append(YeuCauHuyDon(
                    don_hang=order, ly_do="Khách cần kiểm tra lại lựa chọn sản phẩm.",
                    gui_luc=placed + timedelta(minutes=40),
                ))

        DonHang.objects.bulk_update(self.orders, ["phi_van_chuyen"], batch_size=80)
        self.insert(ChiTietDonHang, details)
        self.insert(LichSuDonHang, history)
        self.insert(ThanhToan, payments)
        self.insert(YeuCauHuyDon, cancellations)
        updates = [KhuyenMai(pk=pk, so_luot_da_dung=n) for pk, n in self.coupon_uses.items()]
        KhuyenMai.objects.bulk_update(updates, ["so_luot_da_dung"], batch_size=80)

    def order_items(self, order, staff):
        status, placed = order.trang_thai_don_hang_id, order.dat_luc
        count = self.rng.choices((1, 2, 3, 4, 5), weights=(38, 29, 20, 10, 3))[0]
        items = [
            (product, self.rng.choices((1, 2, 3), weights=(76, 19, 5))[0])
            for product in self.rng.sample(self.sellable, k=count)
        ]
        gross = sum(product.gia_ban * quantity for product, quantity in items)
        order.phi_van_chuyen = 0 if gross >= 799_000 else 30_000
        total = gross + order.phi_van_chuyen
        rows, used_campaigns = [], set()
        use_coupon = self.rng.random() < 0.72
        for product, quantity in items:
            campaign = product.khuyen_mai
            discount = Decimal(0)
            if use_coupon and campaign and self.can_apply(campaign, placed, gross, used_campaigns):
                line_price = quantity * product.gia_ban
                amount = line_price * campaign.gia_tri_giam / 100 if campaign.hinh_thuc == "PHAN_TRAM" else campaign.gia_tri_giam
                discount = min(amount, campaign.muc_giam_toi_da or line_price, line_price).quantize(Decimal("0.01"))
                used_campaigns.add(campaign.pk)
            held_quantity = quantity if status in HOLDING else 0
            self.held[product.pk] += held_quantity
            rows.append(ChiTietDonHang(
                don_hang=order, bien_the_san_pham=product, so_luong=quantity, don_gia_ban_dau=product.gia_ban,
                tien_giam=discount, so_luong_dang_giu=held_quantity,
            ))
            total -= discount
            if status in SHIPPED:
                self.stock_events[product.pk].append(BienDongKho(
                    bien_the_san_pham=product, don_hang_id=order.pk, loai="XUAT", chenh_lech=-quantity,
                    ghi_so_luc=placed + timedelta(hours=20), nguoi_thao_tac=staff, ly_do="Bàn giao đơn cho bên vận chuyển.",
                ))
            if status == "GIAO_THAT_BAI" and self.now - placed >= timedelta(days=3) and self.rng.random() < 0.64:
                self.stock_events[product.pk].append(BienDongKho(
                    bien_the_san_pham=product, don_hang_id=order.pk, loai="NHAN_HANG_HOAN", chenh_lech=quantity,
                    ghi_so_luc=placed + timedelta(days=3), nguoi_thao_tac=staff, ly_do="Nhận lại hàng sau khi giao thất bại.",
                ))
        self.coupon_uses.update(used_campaigns)
        return rows, total

    def can_apply(self, campaign, placed, gross, used_campaigns):
        return (
            campaign.trang_thai in {"KICH_HOAT", "KET_THUC"}
            and campaign.bat_dau_luc <= placed <= campaign.ket_thuc_luc
            and gross >= campaign.gia_tri_don_toi_thieu
            and (
                campaign.gioi_han_luot_dung is None or campaign.pk in used_campaigns
                or self.coupon_uses[campaign.pk] < campaign.gioi_han_luot_dung
            )
        )

    def history_for(self, order, staff, online, paid):
        status, placed = order.trang_thai_don_hang_id, order.dat_luc
        states = [("CHO_THANH_TOAN" if online else "CHO_XAC_NHAN", timedelta(), None)]
        if paid:
            states.append(("CHO_XAC_NHAN", timedelta(minutes=15), None))
        if status in SHIPPED or status == "DANG_XU_LY":
            states.append(("DANG_XU_LY", timedelta(hours=3), staff))
        if status in SHIPPED:
            states.append(("DANG_GIAO", timedelta(hours=20), staff))
        if status in DELIVERED:
            states.append(("GIAO_THANH_CONG", timedelta(days=2), staff))
        if status == "HOAN_THANH":
            states.append(("HOAN_THANH", timedelta(days=4), None))
        if status == "GIAO_THAT_BAI":
            states.append(("GIAO_THAT_BAI", timedelta(days=2), staff))
        if status == "DA_HUY":
            states.append(("DA_HUY", timedelta(hours=4), staff))
        if status == "HET_HAN":
            states.append(("HET_HAN", timedelta(minutes=30), None))

        previous = None
        rows = []
        for new, elapsed, actor in states:
            rows.append(LichSuDonHang(
                don_hang=order, trang_thai_truoc_id=previous, trang_thai_sau_id=new,
                chuyen_trang_thai_luc=placed + elapsed, nguoi_thao_tac=actor,
            ))
            previous = new
        return rows

    def payments_for(self, order, staff, online, paid, amount):
        status, placed = order.trang_thai_don_hang_id, order.dat_luc
        if not online:
            if status not in DELIVERED:
                return []
            received = placed + timedelta(days=2)
            return [ThanhToan(
                don_hang=order, phuong_thuc="COD", so_tien=amount, trang_thai="THANH_CONG",
                ma_giao_dich_doi_tac=f"DEMO-COD-{order.ma_don_hang}", nguoi_xac_nhan=staff,
                tao_luc=received, thanh_toan_luc=received,
            )]

        states = ["THAT_BAI"] * self.rng.choices((0, 1, 2), weights=(64, 28, 8))[0]
        if paid:
            states.append("THANH_CONG")
        elif status == "HET_HAN":
            states.append("HET_HAN")
        elif status == "CHO_THANH_TOAN" and self.rng.random() < 0.83:
            states.append(self.rng.choice(("KHOI_TAO", "CHO_KET_QUA", "DANG_DOI_SOAT")))

        rows = []
        for attempt, payment_status in enumerate(states, 1):
            card = self.rng.random() < 0.25
            providers = ("VNPAY", "CONG_THE_DEMO") if card else ("MOMO", "VNPAY", "SHOPEEPAY", "ZALOPAY", "QR_NGAN_HANG")
            rows.append(ThanhToan(
                don_hang=order, phuong_thuc="THE" if card else "VI_DIEN_TU", nha_cung_cap=self.rng.choice(providers),
                so_tien=amount, trang_thai=payment_status, ma_giao_dich_doi_tac=f"DEMO-{order.ma_don_hang}-{attempt}",
                khoa_chong_trung=UUID(int=self.rng.getrandbits(128), version=4),
                tao_luc=placed + timedelta(minutes=(attempt - 1) * 4), het_han_luc=placed + timedelta(minutes=30),
                thanh_toan_luc=placed + timedelta(minutes=15) if payment_status == "THANH_CONG" else None,
            ))
        return rows


    def create_stock(self):
        all_events = []
        for product in self.products:
            staff = self.rng.choice(self.staff)
            events = self.stock_events[product.pk]
            available = self.rng.choice((0, 1, 3, 5, 7)) if self.rng.random() < 0.19 else self.rng.randint(14, 150)
            events.append(BienDongKho(
                bien_the_san_pham=product, loai="NHAP", chenh_lech=self.rng.randint(1, 18),
                ghi_so_luc=self.now - timedelta(days=45), nguoi_thao_tac=staff, ly_do="Nhập bổ sung theo kỳ.",
            ))
            if self.rng.random() < 0.7:
                events.append(BienDongKho(
                    bien_the_san_pham=product, loai="DIEU_CHINH", chenh_lech=self.rng.choice((-4, -2, -1, 1, 2, 5)),
                    ghi_so_luc=self.now - timedelta(days=9), nguoi_thao_tac=staff, ly_do="Điều chỉnh theo kiểm kê mẫu.",
                ))
            events.sort(key=lambda event: event.ghi_so_luc)
            running = floor = 0
            for event in events:
                running += event.chenh_lech
                floor = min(floor, running)
            opening = max(1, -floor, available + self.held[product.pk] - running)
            all_events.append(BienDongKho(
                bien_the_san_pham=product, loai="NHAP", chenh_lech=opening,
                ghi_so_luc=product.tao_luc, nguoi_thao_tac=staff, ly_do="Nhập tồn đầu kỳ.",
            ))
            all_events.extend(events)
        self.insert(BienDongKho, all_events)

    def create_reviews(self):
        lines = ChiTietDonHang.objects.filter(
            don_hang__ma_don_hang__startswith=ORDER_PREFIX, don_hang__trang_thai_don_hang_id="HOAN_THANH",
        ).select_related("don_hang").order_by("pk")
        reviews = []
        for line in lines:
            if self.rng.random() < 0.33:
                stars = self.rng.choices((3, 4, 5), weights=(9, 31, 60))[0]
                reviewed = line.don_hang.dat_luc + timedelta(days=self.rng.randint(5, 22))
                reviews.append(DanhGia(
                    chi_tiet_don_hang=line, so_sao=stars, noi_dung=self.rng.choice(NHAN_XET[stars]),
                    tao_luc=min(self.now - timedelta(minutes=1), reviewed),
                ))
        self.insert(DanhGia, reviews)
        saved = DanhGia.objects.filter(
            chi_tiet_don_hang__don_hang__ma_don_hang__startswith=ORDER_PREFIX,
        ).select_related("chi_tiet_don_hang").order_by("pk")
        self.insert(AnhDanhGia, [
            AnhDanhGia(
                danh_gia=review, thu_tu=1, url=self.image_urls[review.chi_tiet_don_hang.bien_the_san_pham_id],
                mo_ta_anh="Ảnh minh họa sản phẩm trong bộ dữ liệu mẫu.",
            )
            for review in saved if self.rng.random() < 0.25
        ])

    def create_support(self):
        profiles, ticket_specs = [], []
        for i in range(1, 161):
            refund = self.paid_cancelled[i - 1] if i <= len(self.paid_cancelled) else None
            order = refund or (self.rng.choice(self.orders) if self.rng.random() < 0.42 else None)
            customer_id = None
            if order:
                customer_id = order.thong_tin_ca_nhan.tai_khoan_id
            elif i % 4:
                customer_id = self.rng.choice(self.active_customers).pk
            name = self.names[customer_id] if customer_id else self.person_name()
            email = f"lienhe{i:03d}{EMAIL_DOMAIN}"
            sent = self.now - timedelta(days=self.rng.randint(0, 110), hours=2)
            if order:
                sent = max(sent, order.dat_luc + timedelta(hours=5) if refund else order.dat_luc)
            profiles.append(ThongTinCaNhan(
                tai_khoan_id=customer_id, loai_ho_so="HO_TRO", ho_ten=name, email_lien_he=email, tao_luc=sent,
            ))
            ticket_specs.append((email, order, bool(refund), sent))
        self.insert(ThongTinCaNhan, profiles)

        contacts = {
            profile.email_lien_he: profile for profile in ThongTinCaNhan.objects.filter(
                loai_ho_so="HO_TRO", email_lien_he__endswith=EMAIL_DOMAIN,
            )
        }
        tickets = []
        topics = {
            "TU_VAN": CHU_DE_TU_VAN, "KHIEU_NAI": CHU_DE_KHIEU_NAI, "GOP_Y": CHU_DE_GOP_Y,
            "HOAN_TIEN": ("Yêu cầu hoàn tiền sau khi đơn đã hủy",),
        }
        for i, (email, order, refund, sent) in enumerate(ticket_specs, 1):
            kind = "HOAN_TIEN" if refund else self.rng.choices(("TU_VAN", "KHIEU_NAI", "GOP_Y"), (60, 20, 20))[0]
            subject = self.rng.choice(topics[kind])
            status = self.rng.choices(
                ("CHO_XU_LY", "DANG_XU_LY", "DA_XU_LY", "CHUYEN_CAP_TREN"), (27, 24, 35, 14),
            )[0]
            if refund and status == "DA_XU_LY":
                status = "CHUYEN_CAP_TREN"
            if sent > self.now - timedelta(hours=2):
                status = "CHO_XU_LY"
            staff = self.rng.choice(self.staff) if status != "CHO_XU_LY" else None
            product = self.rng.choice(self.products) if not order and self.rng.random() < 0.55 else None
            tickets.append(YeuCauHoTro(
                thong_tin_ca_nhan=contacts[email], loai=kind, chu_de=f"[Mẫu {i:03d}] {subject}",
                noi_dung=f"{subject}. Nhờ cửa hàng hỗ trợ kiểm tra thông tin giúp mình.",
                gui_luc=sent, trang_thai=status, nguoi_xu_ly=staff, don_hang=order, bien_the_san_pham=product,
            ))
        self.insert(YeuCauHoTro, tickets)

        replies = []
        for ticket in YeuCauHoTro.objects.filter(
            thong_tin_ca_nhan__email_lien_he__endswith=EMAIL_DOMAIN,
        ).select_related("thong_tin_ca_nhan").exclude(nguoi_xu_ly__isnull=True).order_by("pk"):
            responded = ticket.gui_luc + timedelta(minutes=35)
            replies.append(TraoDoiHoTro(
                yeu_cau_ho_tro=ticket, noi_dung="Mộc đã tiếp nhận và đang kiểm tra thông tin bạn gửi.",
                tao_luc=responded, ben_gui="NOI_BO_GUI", tai_khoan_id=ticket.nguoi_xu_ly_id, trang_thai_gui="DA_GUI",
            ))
            if self.rng.random() < 0.66:
                replies.append(TraoDoiHoTro(
                    yeu_cau_ho_tro=ticket, noi_dung="Cảm ơn shop, mình đã nhận được phản hồi.",
                    tao_luc=responded + timedelta(minutes=26), ben_gui="KHACH_GUI",
                    tai_khoan_id=ticket.thong_tin_ca_nhan.tai_khoan_id, trang_thai_gui="DA_GUI",
                ))
        self.insert(TraoDoiHoTro, replies)

    def create_tasks(self):
        topics = (
            "Kiểm kê SKU có tồn thấp", "Rà soát đơn chờ xác nhận", "Kiểm tra túi đóng gói",
            "Đối chiếu giao dịch trong ngày", "Xử lý phiếu tư vấn", "Cập nhật thông tin sản phẩm",
            "Đối chiếu kiện hàng hoàn", "Rà soát chương trình đang áp dụng",
        )
        rows = []
        for i in range(90):
            assignee = self.staff[i % len(self.staff)]
            created = self.now - timedelta(days=self.rng.randint(0, 150), hours=2)
            topic = topics[i % len(topics)]
            rows.append(CongViec(
                ten_cong_viec=f"{topic} #{i + 1:03d}", noi_dung=f"{topic} và ghi kết quả vào hệ thống.",
                nguoi_tao=self.rng.choice(self.managers), nguoi_duoc_giao=assignee, tao_luc=created,
                den_han_luc=created + timedelta(days=self.rng.randint(1, 10)),
                trang_thai=self.rng.choices(
                    ("CHUA_THUC_HIEN", "DANG_THUC_HIEN", "HOAN_THANH", "DA_HUY"), (19, 23, 53, 5),
                )[0],
            ))
        self.insert(CongViec, rows)

