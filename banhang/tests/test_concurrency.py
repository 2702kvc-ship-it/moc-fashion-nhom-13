from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.db import close_old_connections, connections
from django.test import TransactionTestCase, override_settings

from banhang.models import BienDongKho, BienTheSanPham, ChiTietDonHang, DanhMuc, SanPham, TrangThaiDonHang
from banhang.services import accounts, cart, inventory, orders
from banhang.services.errors import Problem


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class ConcurrentCheckoutTest(TransactionTestCase):
    def test_only_one_customer_can_reserve_the_last_sku(self):
        TrangThaiDonHang.objects.get_or_create(pk="CHO_XAC_NHAN", defaults={"ten_trang_thai": "Chờ xác nhận"})
        category = DanhMuc.objects.create(ten_danh_muc="Áo")
        parent = SanPham.objects.create(danh_muc=category, ten_san_pham="Áo")
        product = BienTheSanPham.objects.create(san_pham=parent, sku="LAST-SKU", mau_sac="Nâu", kich_co="M", gia_ban=100000)
        BienDongKho.objects.create(bien_the_san_pham=product, loai="NHAP", chenh_lech=1, ly_do="Tồn ban đầu")

        ready = []
        for index in range(2):
            customer = accounts.create_account(
                f"checkout{index}@example.com", f"091000000{index}", "Người dùng", "MocPassword123", state="HOAT_DONG",
            )
            address = accounts.save_address(
                customer, {"ho_ten": "Khách hàng", "dia_chi": "Hà Nội", "so_dien_thoai_lien_he": customer.so_dien_thoai},
            )
            cart.save_line(customer, product.pk, quantity=1)
            quote = orders.quote(customer, "TIEU_CHUAN", None, "COD")
            ready.append((customer, address.pk, quote["xac_nhan_gia"]))

        gate = Barrier(2, timeout=10)

        def buy(info):
            close_old_connections()
            customer, address_id, confirmation = info
            try:
                gate.wait()
                orders.checkout(customer, shipping="TIEU_CHUAN", coupon=None, channel="COD",
                                confirmation=confirmation, address_id=address_id, address=None, note=None)
                return "created"
            except Problem as exc:
                return exc.code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(buy, ready))

        self.assertCountEqual(outcomes, ["created", "insufficient_stock"])
        self.assertEqual(ChiTietDonHang.objects.filter(bien_the_san_pham=product).count(), 1)
        self.assertEqual(inventory.balances([product.pk])[product.pk]["kha_dung"], 0)

