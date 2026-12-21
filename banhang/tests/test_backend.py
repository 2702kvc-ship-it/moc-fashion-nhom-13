import base64
import hmac
import json
import re
import tempfile
from datetime import datetime, time, timedelta
from decimal import Decimal
from io import BytesIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import uuid4

from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.utils import timezone
from PIL import Image

from banhang.models import (
    BienDongKho, BienTheSanPham, ChiTietDonHang, DanhGia, DonHang, KhuyenMai, LichSuDonHang, PhieuXacThuc,
    ThanhToan, YeuCauHoTro,
)
from banhang.services import accounts, inventory, orders, payment_gateways, payments

PASSWORD = "MocPassword294"


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    MOC_DEMO_PAYMENTS=True,
)
class BackendTest(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client()
        self.customer = self.create_user("shopper", "0900000010")
        self.other = self.create_user("other", "0900000011")
        self.staff = self.create_user("staff", "0900000012", "NHAN_VIEN")
        self.manager = self.create_user("manager", "0900000013", "QUAN_LY")
        self.admin = self.create_user("admin", "0900000014", "ADMIN")
        self.login(self.admin)
        category = self.api("post", "management/categories", {"ten_danh_muc": "Áo mùa hè"}, status=201)
        self.category_id = category["danh_muc_id"]
        parent = self.api("post", "management/products", {
            "danh_muc_id": self.category_id, "ten_san_pham": "Áo mùa hè đỏ",
            "mo_ta": "Mẫu áo mùa hè", "thuong_hieu": "Mộc Fashion",
        }, status=201)
        self.parent = parent["san_pham_id"]
        self.variant = self.api("post", f"management/products/{self.parent}/variants", {
            "sku": "AO-TEST-M", "mau_sac": "Đỏ", "kich_co": "M", "gia_ban": "100000.00", "ton_ban_dau": 5,
            "anh": [{"url": "/static/img/p1.jpg"}],
        }, status=201)
        self.sku = self.variant["bien_the_san_pham_id"]
        self.login(self.customer)
        self.address = self.api("post", "me/addresses", {
            "ho_ten": "Người nhận", "dia_chi": "Hà Nội", "so_dien_thoai_lien_he": "0901234567",
        }, status=201)["thong_tin_ca_nhan_id"]

    def create_user(self, address, phone, role="KHACH_HANG"):
        return accounts.create_account(
            f"{address}@example.com", phone, f"Người dùng {address}", PASSWORD, role=role, state="HOAT_DONG",
        )

    def api(self, method, path, value=None, status=200):
        client_method = getattr(self.client, method)
        route, _, query = path.partition("?")
        kwargs = {"data": json.dumps(value or {}), "content_type": "application/json"} if method in (
            "post", "put", "patch",
        ) else {}
        response = client_method(f"/api/v1/{route}/{('?' + query) if query else ''}", **kwargs)
        self.assertEqual(response.status_code, status, response.content[:2000])
        if status >= 400:
            return response.json()["error"]
        if status == 204:
            return None
        return response.json()["data"]

    def login(self, account):
        return self.api("post", "auth/login", {"dinh_danh": account.email, "mat_khau": PASSWORD})

    def draft(self, amount=2, channel="COD", coupon=None):
        self.api("post", "cart", {"bien_the_san_pham_id": self.sku, "so_luong": amount})
        options = {"kenh_thanh_toan": channel, "ma_giam_gia": coupon}
        quote = self.api("post", "checkout/quote", options)
        return {**options, "xac_nhan_gia": quote["xac_nhan_gia"], "thong_tin_ca_nhan_id": self.address}

    def buy(self, amount=2, channel="COD", coupon=None):
        return self.api("post", "checkout", self.draft(amount, channel, coupon), status=201)

    def state(self, order, target, **fields):
        return self.api("post", f"management/orders/{order}/state", {"trang_thai": target, **fields})

    def test_otp_attempt_is_saved_and_activates_account(self):
        self.api("post", "auth/logout")
        result = self.api("post", "auth/register", {
            "ho_ten": "Người dùng mới", "email": "new@example.com", "so_dien_thoai": "0900000031",
            "mat_khau": PASSWORD, "xac_nhan_mat_khau": PASSWORD,
        }, status=201)
        code = re.search(r"\b[0-9]{6}\b", mail.outbox[-1].body).group()
        self.assertEqual(result["trang_thai"], "CHO_XAC_NHAN")
        phone_login = {"dinh_danh": "0900000031", "mat_khau": PASSWORD}
        denied = self.api("post", "auth/login", {**phone_login, "mat_khau": "sai"}, status=401)
        self.assertNotIn("email", denied)
        for identity in (phone_login["dinh_danh"], result["email"]):
            pending = self.api("post", "auth/login", {**phone_login, "dinh_danh": identity}, status=403)
            self.assertEqual((pending["code"], pending["email"]), ("verification_required", result["email"]))
        self.assertIsNone(self.api("get", "auth/session"))
        purpose = {"email": "new@example.com", "muc_dich": "DANG_KY"}
        self.api("post", "auth/verify", {**purpose, "otp": "111111" if code != "111111" else "222222"}, status=400)
        self.assertEqual(PhieuXacThuc.objects.get(tai_khoan__email="new@example.com").so_lan_sai, 1)
        self.api("post", "auth/verify", {**purpose, "otp": code})
        self.api("post", "auth/verify", {**purpose, "otp": code}, status=400)
        self.api("post", "auth/login", phone_login)
        self.assertEqual(self.api("get", "me")["ho_so"]["ho_ten"], "Người dùng mới")
        self.client = Client(enforce_csrf_checks=True)
        self.api("post", "auth/logout", {}, status=403)
        csrf = self.api("get", "csrf")["csrf_token"]
        self.assertEqual(self.client.post("/api/v1/auth/logout/", "{}", content_type="application/json",
                                          HTTP_X_CSRFTOKEN=csrf).status_code, 200)

    def test_catalog_quote_inventory_and_cod_lifecycle(self):
        result = self.api("get", "products?q=Ao+mua+he+do")
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["items"][0]["anh"][0]["url"], "/static/img/p1.jpg")
        draft = self.draft()
        BienTheSanPham.objects.filter(pk=self.sku).update(gia_ban=110000)
        self.assertEqual(self.api("post", "checkout", draft, status=409)["code"], "quote_changed")
        self.assertEqual(DonHang.objects.count(), 0)
        self.api("delete", f"cart/{self.sku}")
        item = self.buy()
        self.assertEqual(item["tong_tien"], "250000.00")
        self.assertEqual(inventory.balances([self.sku])[self.sku], {"ton_thuc_te": 5, "dang_giu": 2, "kha_dung": 3})
        order_id = item["don_hang_id"]
        line_id = item["items"][0]["chi_tiet_don_hang_id"]
        review_path = f"products/{self.parent}/reviews"
        self.assertEqual(self.api("get", review_path)["co_the_danh_gia"], [])
        self.login(self.other)
        self.api("get", f"orders/{order_id}", status=404)
        self.api("post", f"orders/{order_id}/actions/receive", status=404)
        self.login(self.staff)
        self.api("get", "management/inventory")
        self.state(order_id, "DANG_XU_LY")
        self.state(order_id, "DANG_GIAO")
        self.assertEqual(inventory.balances([self.sku])[self.sku]["ton_thuc_te"], 3)
        self.state(order_id, "GIAO_THANH_CONG", ma_bien_nhan_cod="COD-TEST-0001")
        self.assertEqual(ThanhToan.objects.get(don_hang_id=order_id).so_tien, Decimal("250000.00"))
        self.login(self.customer)
        self.api("post", f"orders/{order_id}/actions/receive")
        purchase = self.api("get", review_path)["co_the_danh_gia"]
        self.assertEqual([(row["don_hang_id"], row["chi_tiet_don_hang_id"]) for row in purchase], [(order_id, line_id)])
        self.login(self.other)
        self.assertEqual(self.api("get", review_path)["co_the_danh_gia"], [])
        self.login(self.customer)
        review_edit_path = f"orders/{order_id}/lines/{line_id}/review"
        created = self.api("post", review_edit_path, {
            "so_sao": 5, "noi_dung": "Áo đẹp", "anh": [{"url": "/static/img/p1.jpg"}],
        }, status=201)
        self.assertEqual(self.api("get", review_path)["co_the_danh_gia"], [])
        self.api("post", review_edit_path, {"so_sao": 5, "noi_dung": "Trùng"}, status=409)
        self.assertEqual(self.api("get", review_path)["items"][0]["quan_ly_danh_gia"], {
            "don_hang_id": order_id, "chi_tiet_don_hang_id": line_id,
        })
        self.assertTrue(self.api("get", f"orders/{order_id}")["items"][0]["danh_gia_co_the_sua_xoa"])
        updated = self.api("patch", review_edit_path, {"so_sao": 4, "noi_dung": "Áo đẹp, vừa kích cỡ"})
        self.assertEqual(updated["noi_dung"], "Áo đẹp, vừa kích cỡ")
        self.assertEqual(updated["anh"], created["anh"])
        self.assertEqual(self.api("get", f"products/{self.parent}")["diem_trung_binh"], 4.0)
        self.api("patch", "me", {"ho_ten": "Hồ sơ mới tên Linh", "dia_chi": "Địa chỉ hồ sơ mới"})
        self.assertEqual(self.api("get", "auth/session")["ho_so"]["ho_ten"], "Hồ sơ mới tên Linh")
        self.assertEqual(self.api("get", review_path)["items"][0]["nguoi_gui"], "Linh")
        self.assertEqual(self.api("get", f"orders/{order_id}")["giao_nhan"]["ho_ten"], "Người nhận")
        self.login(self.manager)
        today = timezone.localdate()
        result = self.api("get", f"management/reports/doanh-thu?tu_ngay={today}&den_ngay={today}")
        self.assertEqual(result["tong_thu"], "250000.00")
        reviews = self.api("get", "management/feedback?q=Linh")
        self.assertEqual(reviews["so_luot"], 1)
        self.assertEqual(reviews["items"][0]["nguoi_gui"], "Hồ sơ mới tên Linh")

        self.login(self.other)
        public_review = self.api("get", review_path)["items"][0]
        self.assertNotIn("quan_ly_danh_gia", public_review)
        self.assertNotIn("chi_tiet_don_hang_id", public_review)
        self.api("patch", review_edit_path, {"so_sao": 1}, status=404)
        self.api("delete", review_edit_path, status=404)
        self.api("post", "auth/logout")
        self.assertNotIn("quan_ly_danh_gia", self.api("get", review_path)["items"][0])

        self.login(self.customer)
        with override_settings(MOC_REVIEW_EDIT_DAYS=0):
            self.assertNotIn("quan_ly_danh_gia", self.api("get", review_path)["items"][0])
            self.assertFalse(self.api("get", f"orders/{order_id}")["items"][0]["danh_gia_co_the_sua_xoa"])
            self.assertEqual(self.api("delete", review_edit_path, status=409)["code"], "review_window_closed")
        self.api("delete", review_edit_path)
        self.assertEqual(self.api("get", review_path)["items"], [])
        self.assertEqual(self.api("get", f"products/{self.parent}")["so_luot"], 0)
        self.assertEqual(DanhGia.objects.get(pk=created["danh_gia_id"]).trang_thai, "DA_AN")

    def test_business_dashboard_uses_receipt_delivery_and_stock_dates(self):
        today = timezone.localdate()
        yesterday = today - timedelta(days=1)
        midnight = timezone.make_aware(datetime.combine(yesterday, time.min))
        first_payment = midnight + timedelta(minutes=1)
        next_payment = first_payment + timedelta(days=1)
        BienDongKho.objects.filter(bien_the_san_pham_id=self.sku, loai="NHAP").update(
            ghi_so_luc=midnight - timedelta(minutes=1),
        )

        first = self.buy(amount=2)["don_hang_id"]
        second = self.buy(amount=1)["don_hang_id"]
        self.buy(amount=1, channel="TRUC_TUYEN")
        self.login(self.staff)
        for order_id, receipt_time in ((first, first_payment), (second, next_payment)):
            self.state(order_id, "DANG_XU_LY")
            self.state(order_id, "DANG_GIAO")
            self.state(order_id, "GIAO_THANH_CONG", ma_bien_nhan_cod=f"REPORT-{order_id}")
            ThanhToan.objects.filter(don_hang_id=order_id).update(thanh_toan_luc=receipt_time)
            LichSuDonHang.objects.filter(don_hang_id=order_id, trang_thai_sau_id="GIAO_THANH_CONG").update(
                chuyen_trang_thai_luc=receipt_time,
            )
            BienDongKho.objects.filter(don_hang_id=order_id, loai="XUAT").update(ghi_so_luc=receipt_time)

        DonHang.objects.filter(pk=first).update(dat_luc=midnight - timedelta(days=1))
        DonHang.objects.filter(pk=second).update(dat_luc=next_payment)
        LichSuDonHang.objects.create(don_hang_id=first, trang_thai_truoc_id="DANG_GIAO",
                                    trang_thai_sau_id="GIAO_THANH_CONG", chuyen_trang_thai_luc=next_payment)
        accounts.update_profile(self.customer, {}, {"ho_ten": "Tên khách mới"})
        route = f"management/reports/tong-quan?tu_ngay={yesterday}&den_ngay={today}"
        self.api("get", route, status=403)
        self.login(self.admin)
        report = self.api("get", route)
        self.assertEqual(report["don_vi_thoi_gian"], "ngay")
        self.assertEqual(report["tong_thu"], "360000.00")
        self.assertEqual(report["thu_trung_binh"], "180000.00")
        self.assertEqual(report["tong_don"], 2)
        self.assertEqual(report["so_don_da_thu"], 2)
        self.assertEqual(report["so_khach_mua"], 1)
        self.assertEqual(report["so_khach_mua_lai"], 1)
        self.assertEqual(report["top_khach_hang"][0]["ho_ten"], "Tên khách mới")
        self.assertEqual(report["top_san_pham"][0]["so_luong_ban"], 3)
        self.assertEqual([row["tien_da_thu"] for row in report["items"]], ["230000.00", "130000.00"])
        self.assertEqual([row["so_luong_ban"] for row in report["items"]], [2, 1])
        self.assertEqual([row["ton_cuoi_ky"] for row in report["items"]], [3, 2])
        self.assertEqual(report["ton_hien_tai"]["kha_dung"], 1)
        self.assertEqual(report["ton_hien_tai"]["dang_giu"], 1)
        csv_file = self.client.get(f"/api/v1/management/reports/tong-quan/?tu_ngay={yesterday}&den_ngay={today}&format=csv")
        self.assertEqual(csv_file.status_code, 200)
        self.assertIn("tien_da_thu,so_giao_dich,so_don,so_luong_ban,ton_cuoi_ky", csv_file.content.decode("utf-8-sig"))

        self.login(self.manager)
        self.assertEqual(self.api("get", route)["items"], report["items"])
        start = today - timedelta(days=364)
        annual = self.api("get", f"management/reports/tong-quan?tu_ngay={start}&den_ngay={today}")
        self.assertEqual(annual["don_vi_thoi_gian"], "thang")
        self.assertEqual(annual["items"][0]["tu_ngay"], start.isoformat())
        self.assertEqual(annual["items"][-1]["den_ngay"], today.isoformat())
        self.assertEqual(annual["tong_thu"], report["tong_thu"])

    def test_password_reset_delivers_email_and_handles_unknown_addresses(self):
        self.api("post", "auth/logout")
        purpose = {"email": self.customer.email, "muc_dich": "DAT_LAI_MAT_KHAU"}
        with patch("banhang.services.accounts.send_mail", return_value=0):
            self.api("post", "auth/otp", purpose, status=202)
        self.assertTrue(PhieuXacThuc.objects.get(tai_khoan=self.customer).dung_luc)
        accepted = self.api("post", "auth/otp", purpose, status=202)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.customer.email])
        self.assertIn("đặt lại mật khẩu", mail.outbox[0].subject)
        code = re.search(r"\b[0-9]{6}\b", mail.outbox[0].body).group()
        self.assertEqual(self.api("post", "auth/otp", {**purpose, "email": "unknown@example.com"}, status=202), accepted)
        self.assertEqual(len(mail.outbox), 1)
        secret = "MocResetPassword239"
        self.api("post", "auth/verify", {**purpose, "otp": code, "mat_khau": secret, "xac_nhan_mat_khau": secret})
        self.api("post", "auth/login", {"dinh_danh": self.customer.email, "mat_khau": secret})

    def test_notification_inbox_is_private_and_read_all_keeps_newer_events(self):
        self.assertEqual(Client().get("/api/v1/notifications/").status_code, 401)
        order_id = self.buy()["don_hang_id"]
        first = self.api("get", "notifications")["items"][0]
        self.assertEqual(first["duong_dan"], f"/account/orders/{order_id}/")
        self.assertIsNone(first["da_doc_luc"])
        self.login(self.staff)
        self.state(order_id, "DANG_XU_LY")
        self.login(self.other)
        self.assertEqual(self.api("get", "notifications")["items"], [])
        self.api("post", f"notifications/{first['thong_bao_id']}/read", status=404)
        self.login(self.customer)
        self.api("post", "notifications/read-all", {"den_thong_bao_id": first["thong_bao_id"]}, status=204)
        self.assertEqual(self.api("get", "notifications?summary=1"), {"chua_doc": 1})
        newest, older = self.api("get", "notifications")["items"]
        self.assertIsNotNone(older["da_doc_luc"])
        self.api("post", f"notifications/{newest['thong_bao_id']}/read", status=204)
        self.assertEqual(self.api("get", "notifications?summary=1"), {"chua_doc": 0})

    def test_chat_isolates_customer_threads_and_images(self):
        self.assertEqual(Client().get("/api/v1/chat/").status_code, 401)
        self.assertEqual(self.api("get", "chat")["items"], [])

        def send(text="", room_id=None, *, photo=False, status=201):
            fields = {"noi_dung": text}
            if room_id is not None:
                fields["hoi_thoai_id"] = room_id
            if photo:
                output = BytesIO()
                Image.new("RGB", (24, 28), "lightblue").save(output, "PNG")
                fields["anh"] = SimpleUploadedFile("private.png", output.getvalue(), content_type="image/png")
            reply = self.client.post("/api/v1/chat/send/", fields)
            self.assertEqual(reply.status_code, status, reply.content)
            return reply.json().get("data")

        send(status=400)
        first = send("Cho mình hỏi về áo", photo=True)
        room = first["hoi_thoai_id"]
        self.api("patch", "me", {"ho_ten": "Tên mới trong chat"})
        image = self.client.get(first["anh_url"])
        self.assertEqual(image["Content-Type"], "image/jpeg")
        self.assertEqual(image["Cache-Control"], "no-store")
        self.assertTrue(image.content.startswith(b"\xff\xd8"))
        self.login(self.other)
        second = send("Mình cần chọn cỡ")
        self.assertNotEqual(second["hoi_thoai_id"], room)
        self.assertEqual([item["hoi_thoai_id"] for item in self.api("get", "chat")["items"]], [second["hoi_thoai_id"]])
        self.api("get", f"chat/{room}/messages", status=404)
        self.assertEqual(self.client.get(first["anh_url"]).status_code, 404)
        send("Gửi nhầm hội thoại", room, status=404)
        invalid = self.client.post("/api/v1/chat/send/", {"anh": SimpleUploadedFile("f.png", b"<script />")})
        self.assertEqual(invalid.status_code, 400)

        for actor in (self.staff, self.manager, self.admin):
            self.login(actor)
            inbox = {item["hoi_thoai_id"]: item["tieu_de"] for item in self.api("get", "chat")["items"]}
            self.assertCountEqual(inbox, [room, second["hoi_thoai_id"]])
            self.assertEqual(inbox[room], "Tên mới trong chat")
            self.assertEqual(self.client.get(first["anh_url"]).status_code, 200)
            last = send("Shop trả lời", room, photo=actor == self.staff)
        self.assertEqual(self.api("get", "chat")["items"][0]["hoi_thoai_id"], room)
        self.login(self.customer)
        recent = self.api("get", f"chat/{room}/messages?limit=2")
        self.assertTrue(recent["con_tin"])
        self.assertEqual(recent["items"][-1]["tin_nhan_id"], last["tin_nhan_id"])
        older = self.api("get", f"chat/{room}/messages?before={recent['items'][0]['tin_nhan_id']}")["items"]
        self.assertEqual(older[0]["tin_nhan_id"], first["tin_nhan_id"])
        self.assertTrue(older[0]["cua_toi"])
        self.assertFalse(older[1]["cua_toi"])
        self.assertEqual(older[1]["nguoi_gui"], "Mộc Fashion")
        self.assertEqual(self.client.get(older[1]["anh_url"]).status_code, 200)

    def test_existing_support_ticket_uses_current_account_contact(self):
        ticket = self.api("post", "support/contact", {
            "loai": "TU_VAN", "chu_de": "Hỏi về sản phẩm", "noi_dung": "Xin tư vấn",
        }, status=201)
        accounts.update_profile(self.customer, {"email": "new-contact@example.com", "so_dien_thoai": "0941234567"},
                                {"ho_ten": "Người liên hệ mới"})
        self.login(self.staff)
        path = f"management/support/{ticket['yeu_cau_ho_tro_id']}"
        contact = self.api("get", path)["lien_he"]
        self.assertEqual(contact["ho_ten"], "Người liên hệ mới")
        self.assertEqual(contact["email_lien_he"], "new-contact@example.com")
        self.assertEqual(contact["so_dien_thoai_lien_he"], "0941234567")
        found = self.api("get", "management/support?q=Người liên hệ mới")["items"]
        self.assertEqual([item["yeu_cau_ho_tro_id"] for item in found], [ticket["yeu_cau_ho_tro_id"]])
        with self.captureOnCommitCallbacks(execute=True):
            self.api("post", path + "/replies", {"noi_dung": "Phản hồi từ cửa hàng"}, status=201)
        self.assertEqual(mail.outbox[-1].to, ["new-contact@example.com"])
        self.customer.refresh_from_db()
        self.login(self.customer)
        self.assertEqual(self.api("get", "notifications")["items"][0]["duong_dan"],
                         f"/account/support/{ticket['yeu_cau_ho_tro_id']}/")

    def test_catalog_groups_skus_and_reserves_only_the_selected_variant(self):
        self.login(self.admin)
        path = f"management/products/{self.parent}/variants"
        blue = {"sku": "AO-TEST-L", "mau_sac": "Xanh", "kich_co": "L", "gia_ban": "125000", "ton_ban_dau": 1}
        other = self.api("post", path, blue, status=201)["bien_the_san_pham_id"]
        self.api("post", path, {**blue, "sku": "AO-TEST-DUP"}, status=409)
        self.login(self.customer)
        page = self.api("get", "products?sort=gia_tang")
        self.assertEqual(page["total"], 1)
        self.assertEqual(page["items"][0]["so_bien_the"], 2)
        detail = self.api("get", f"products/{self.parent}")
        self.assertCountEqual([row["sku"] for row in detail["bien_the"]], ["AO-TEST-M", "AO-TEST-L"])
        self.assertEqual(self.api("get", "products?mau_sac=Xanh&kich_co=M")["total"], 0)
        self.assertEqual(self.api("get", "products?mau_sac=Xanh&kich_co=L")["total"], 1)
        self.api("post", "cart", {"bien_the_san_pham_id": other, "so_luong": 1})
        quote = self.api("post", "checkout/quote", {"kenh_thanh_toan": "COD"})
        self.api("post", "checkout", {
            "kenh_thanh_toan": "COD", "xac_nhan_gia": quote["xac_nhan_gia"], "thong_tin_ca_nhan_id": self.address,
        }, status=201)
        self.assertEqual(inventory.balances([self.sku, other])[other]["kha_dung"], 0)
        self.assertEqual(inventory.balances([self.sku])[self.sku]["kha_dung"], 5)
        self.login(self.admin)
        version = self.api("get", path + f"/{other}")["phien_ban"]
        self.assertEqual(self.api("patch", path + f"/{other}", {
            "phien_ban": version, "kich_co": "XL",
        }, status=409)["code"], "variant_in_orders")
        self.assertEqual(self.api("get", f"management/inventory/{other}/movements")["dang_giu"], 1)

    def test_cancellation_and_return_do_not_corrupt_stock(self):
        item = self.buy()
        order_id = item["don_hang_id"]
        self.api("post", f"orders/{order_id}/actions/cancel", {"ly_do": "Đổi ý"}, status=201)
        self.login(self.staff)
        self.api("post", f"management/orders/{order_id}/state", {"trang_thai": "DANG_XU_LY"}, status=409)
        self.api("post", f"management/orders/{order_id}/cancel-decision", {"chap_nhan": True})
        self.assertEqual(inventory.balances([self.sku])[self.sku]["kha_dung"], 5)
        self.login(self.customer)
        order_id = self.buy()["don_hang_id"]
        self.login(self.staff)
        self.state(order_id, "DANG_XU_LY")
        self.state(order_id, "DANG_GIAO")
        self.state(order_id, "GIAO_THAT_BAI", ghi_chu="Không gặp người nhận")
        ret = {"bien_the_san_pham_id": self.sku, "so_luong": 1, "ly_do": "Nhập lại 1 áo"}
        self.api("post", f"management/orders/{order_id}/return", ret, status=201)
        self.api("post", f"management/orders/{order_id}/return", {**ret, "so_luong": 2}, status=409)
        self.state(order_id, "DANG_GIAO")
        self.assertEqual(inventory.balances([self.sku])[self.sku]["ton_thuc_te"], 3)
        self.assertEqual(BienDongKho.objects.filter(don_hang_id=order_id).count(), 3)

    def test_payment_ambiguous_failure_retry_and_duplicates(self):
        order = self.buy(channel="TRUC_TUYEN")
        order_id = order["don_hang_id"]
        path = f"orders/{order_id}/payments"
        key = str(uuid4())
        first = self.api("post", path, {"nha_cung_cap": "DEMO_CARD", "khoa_chong_trung": key}, status=201)
        same = self.api("post", path, {"nha_cung_cap": "DEMO_CARD", "khoa_chong_trung": key})
        self.assertEqual(first["thanh_toan_id"], same["thanh_toan_id"])
        demo = f"payments/demo/{first['thanh_toan_id']}"
        self.api("post", demo, {"ket_qua": "DANG_DOI_SOAT"})
        self.api("post", path, {"nha_cung_cap": "DEMO_QR", "khoa_chong_trung": str(uuid4())}, status=409)
        self.api("post", demo, {"ket_qua": "THAT_BAI"})
        attempt = self.api("post", path, {"nha_cung_cap": "DEMO_QR", "khoa_chong_trung": str(uuid4())}, status=201)
        pid = attempt["thanh_toan_id"]
        payments.apply_result(pid, "THANH_CONG", Decimal(1), "amount-mismatch")
        self.assertEqual(ThanhToan.objects.get(pk=pid).trang_thai, "DANG_DOI_SOAT")
        for _ in range(2):
            self.api("post", f"payments/demo/{pid}", {"ket_qua": "THANH_CONG"})
        self.assertEqual(ThanhToan.objects.filter(don_hang_id=order_id, trang_thai="THANH_CONG").count(), 1)
        self.assertEqual(self.api("get", f"orders/{order_id}")["trang_thai_don_hang_id"], "CHO_XAC_NHAN")

    def test_late_payment_opens_refund_and_keeps_order_expired(self):
        order_id = self.buy(channel="TRUC_TUYEN")["don_hang_id"]
        payment = self.api("post", f"orders/{order_id}/payments", {
            "nha_cung_cap": "DEMO_QR", "khoa_chong_trung": str(uuid4()),
        }, status=201)
        DonHang.objects.filter(pk=order_id).update(het_han_giu_hang_luc=timezone.now() - timedelta(seconds=1))
        self.assertTrue(orders.expire_one(order_id))
        self.assertFalse(orders.expire_one(order_id))
        self.api("post", f"payments/demo/{payment['thanh_toan_id']}", {"ket_qua": "THANH_CONG"})
        self.assertEqual(YeuCauHoTro.objects.filter(don_hang_id=order_id, loai="HOAN_TIEN").count(), 1)
        self.assertEqual(self.api("get", f"orders/{order_id}")["trang_thai_don_hang_id"], "HET_HAN")
        self.assertEqual(ChiTietDonHang.objects.get(don_hang_id=order_id).so_luong_dang_giu, 0)

    @override_settings(DEBUG=False, MOC_DEMO_PAYMENTS=False, MOC_DEMO_PAYMENT_PROVIDERS=("DEMO_QR", "DEMO_CARD"))
    def test_public_demo_limits_simulators_and_records_checkout_results(self):
        method_codes = [row["nha_cung_cap"] for row in self.api("get", "payment-methods")]
        self.assertEqual({code for code in method_codes if code.startswith("DEMO_")}, {"DEMO_QR", "DEMO_CARD"})
        order_id = self.buy(channel="TRUC_TUYEN")["don_hang_id"]
        path = f"orders/{order_id}/payments"
        with override_settings(MOC_DEMO_PAYMENTS=True, MOC_DEMO_PAYMENT_PROVIDERS=()):
            wallet = self.api("post", path, {"nha_cung_cap": "DEMO_WALLET", "khoa_chong_trung": str(uuid4())}, status=201)
        wallet_route = f"payments/demo/{wallet['thanh_toan_id']}"
        self.assertEqual(self.client.get(wallet["checkout_url"]).status_code, 404)
        self.api("post", wallet_route, {"ket_qua": "THANH_CONG"}, status=404)
        with override_settings(MOC_DEMO_PAYMENTS=True, MOC_DEMO_PAYMENT_PROVIDERS=()):
            self.api("post", wallet_route, {"ket_qua": "THAT_BAI"})
        self.api("post", path, {"nha_cung_cap": "DEMO_WALLET", "khoa_chong_trung": str(uuid4())}, status=409)

        card = self.api("post", path, {"nha_cung_cap": "DEMO_CARD", "khoa_chong_trung": str(uuid4())}, status=201)
        self.assertContains(self.client.get(card["checkout_url"]), "Thẻ mô phỏng")
        card_route = f"payments/demo/{card['thanh_toan_id']}"
        waiting = self.api("post", card_route, {"ket_qua": "DANG_DOI_SOAT"})
        self.assertEqual(waiting["checkout_url"], card["checkout_url"])
        self.assertEqual(waiting["trang_thai"], "DANG_DOI_SOAT")
        self.assertEqual(self.api("get", f"orders/{order_id}")["trang_thai_don_hang_id"], "CHO_THANH_TOAN")
        self.api("post", card_route, {"ket_qua": "THAT_BAI"})

        qr = self.api("post", path, {"nha_cung_cap": "DEMO_QR", "khoa_chong_trung": str(uuid4())}, status=201)
        qr_route = f"payments/demo/{qr['thanh_toan_id']}"
        self.assertContains(self.client.get(qr["checkout_url"]), "QR ngân hàng mô phỏng")
        self.login(self.other)
        self.api("post", qr_route, {"ket_qua": "THANH_CONG"}, status=404)
        self.login(self.customer)
        with override_settings(MOC_DEMO_PAYMENT_PROVIDERS=()):
            self.api("post", qr_route, {"ket_qua": "THANH_CONG"}, status=404)
        self.api("post", qr_route, {"ket_qua": "THANH_CONG"})
        self.assertEqual(self.api("get", f"orders/{order_id}")["trang_thai_don_hang_id"], "CHO_XAC_NHAN")

    def test_admin_promotion_and_rowversion(self):
        self.login(self.admin)
        now = timezone.now()
        promo = self.api("post", "management/promotions", {
            "ten_chuong_trinh": "Ưu đãi test", "ma_giam_gia": "GIAM10", "hinh_thuc": "PHAN_TRAM",
            "gia_tri_giam": "10.00", "bat_dau_luc": (now - timedelta(days=1)).isoformat(),
            "ket_thuc_luc": (now + timedelta(days=1)).isoformat(), "gioi_han_luot_dung": 1,
            "trang_thai": "KICH_HOAT",
        }, status=201)
        promo_id = promo["khuyen_mai_id"]
        route = f"management/products/{self.parent}/variants/{self.sku}"
        self.api("patch", route, {"phien_ban": self.variant["phien_ban"], "khuyen_mai_id": promo_id})
        self.api("patch", route, {"phien_ban": self.variant["phien_ban"], "gia_ban": "90000"}, status=409)
        self.assertEqual(self.api("get", "promotions")["items"][0]["ma_giam_gia"], "GIAM10")
        self.login(self.customer)
        order = self.buy(coupon="GIAM10")
        self.assertEqual(order["tong_tien"], "210000.00")
        self.assertEqual(KhuyenMai.objects.get(pk=promo_id).so_luot_da_dung, 1)
        self.api("post", "cart", {"bien_the_san_pham_id": self.sku, "so_luong": 1})
        self.api("post", "checkout/quote", {"kenh_thanh_toan": "COD", "ma_giam_gia": "GIAM10"}, status=409)

    def test_guest_contact_support_and_manager_tasks(self):
        self.api("post", "auth/logout")
        ticket = self.api("post", "support/contact", {
            "ho_ten": "Khách ghé", "email_lien_he": "guest@example.com", "loai": "GOP_Y",
            "chu_de": "Góp ý", "noi_dung": "Bổ sung hình ảnh sản phẩm",
        }, status=201)["yeu_cau_ho_tro_id"]
        self.login(self.staff)
        self.api("get", f"management/support/{ticket}")
        with self.captureOnCommitCallbacks(execute=True):
            self.api("post", f"management/support/{ticket}/replies", {"noi_dung": "Cảm ơn bạn"}, status=201)
        self.api("patch", f"management/support/{ticket}", {"trang_thai": "CHUYEN_CAP_TREN"})
        self.api("get", "management/tasks", status=403)
        self.login(self.manager)
        self.api("get", f"management/feedback/ho-tro/{ticket}")
        self.api("patch", f"management/support/{ticket}", {"trang_thai": "DA_XU_LY"}, status=403)
        task = self.api("post", "management/tasks", {
            "ten_cong_viec": "Kiểm kho", "noi_dung": "Kiểm kê ca tối", "nguoi_duoc_giao_id": self.staff.pk,
            "den_han_luc": (timezone.now() + timedelta(days=1)).isoformat(),
        }, status=201)
        self.login(self.staff)
        route = f"management/my-tasks/{task['cong_viec_id']}"
        self.api("patch", route, {"phien_ban": task["phien_ban"], "trang_thai": "DANG_THUC_HIEN"})
        self.assertEqual(self.api("patch", route, {
            "phien_ban": task["phien_ban"], "trang_thai": "HOAN_THANH",
        }, status=409)["code"], "stale_version")

    def test_profile_address_versions_and_image_upload(self):
        order = self.buy()
        updated = self.api("put", f"me/addresses/{self.address}", {
            "ho_ten": "Người nhận mới", "so_dien_thoai_lien_he": "0901234568", "dia_chi": "Hải Phòng",
        })
        self.assertNotEqual(updated["thong_tin_ca_nhan_id"], self.address)
        history = self.api("get", f"orders/{order['don_hang_id']}")
        self.assertEqual(history["giao_nhan"]["dia_chi"], "Hà Nội")
        with tempfile.TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            image = BytesIO()
            Image.new("RGB", (12, 12)).save(image, "PNG")
            response = self.client.post("/api/v1/images/", {"anh": SimpleUploadedFile("photo.png", image.getvalue())})
            self.assertEqual(response.status_code, 201, response.content)
            url = response.json()["data"]["url"]
            self.assertEqual(self.api("patch", "me", {"anh_dai_dien_url": url})["ho_so"]["anh_dai_dien_url"], url)
            invalid = self.client.post("/api/v1/images/", {"anh": SimpleUploadedFile("fake.png", b"<html>")})
            self.assertEqual(invalid.status_code, 400)

    @override_settings(MOC_MOMO={
        "access_key": "test-access", "secret_key": "test-secret", "partner_code": "test-partner",
        "ipn_url": "https://example.test/ipn", "redirect_url": "https://example.test/return",
    })
    def test_momo_ipn_requires_signature_and_matches_reference(self):
        order_id = self.buy(channel="TRUC_TUYEN")["don_hang_id"]
        payment, _ = payments._allocate(self.customer, order_id, "MOMO", uuid4())
        event = dict.fromkeys(payment_gateways.MOMO_FIELDS, "")
        event.update(
            amount=int(payment.so_tien), orderId=payment_gateways.reference(payment),
            partnerCode="test-partner", requestId=str(payment.khoa_chong_trung), resultCode=0,
            responseTime=123456, transId=998877,
        )
        self.api("post", "payments/momo/ipn", {**event, "signature": "x"}, status=403)
        signature = payment_gateways._sign(event, payment_gateways.MOMO_FIELDS)
        self.api("post", "payments/momo/ipn", {**event, "signature": signature}, status=204)
        payment.refresh_from_db()
        self.assertEqual(payment.trang_thai, "THANH_CONG")

    @override_settings(
        MOC_VNPAY={"tmn_code": "MOC00001", "hash_secret": "vnp-fixture"},
        MOC_PAYMENT_PUBLIC_ORIGIN="https://moc.example",
    )
    def test_vnpay_signed_checkout_and_ipn(self):
        order_id = self.buy(channel="TRUC_TUYEN")["don_hang_id"]
        payment_path = f"orders/{order_id}/payments"
        start = {"nha_cung_cap": "VNPAY", "khoa_chong_trung": str(uuid4())}
        payment = self.api("post", payment_path, start, status=201)
        self.assertEqual(self.api("post", payment_path, start)["thanh_toan_id"], payment["thanh_toan_id"])
        checkout = urlsplit(payment["checkout_url"])
        query, signature = checkout.query.rsplit("&vnp_SecureHash=", 1)
        self.assertEqual(checkout.hostname, "sandbox.vnpayment.vn")
        self.assertEqual(signature, hmac.new(b"vnp-fixture", query.encode(), "sha512").hexdigest())
        values = {name: items[0] for name, items in parse_qs(query).items()}
        self.assertEqual(int(values["vnp_Amount"]), int(Decimal(payment["so_tien"]) * 100))
        self.assertEqual(values["vnp_ReturnUrl"], f"https://moc.example/payment/{order_id}/?gateway_return=1")
        self.assertEqual(self.client.get(f"/payment/{order_id}/?gateway_return=1&vnp_ResponseCode=00").status_code, 200)
        self.assertEqual(DonHang.objects.get(pk=order_id).trang_thai_don_hang_id, "CHO_THANH_TOAN")
        values = {name: values[name] for name in ("vnp_TmnCode", "vnp_TxnRef", "vnp_OrderInfo", "vnp_Amount")}
        values.update(vnp_ResponseCode="00", vnp_TransactionStatus="00", vnp_TransactionNo="4001209")
        webhook = Client(enforce_csrf_checks=True)

        def ipn(event, valid=True):
            query = urlencode(sorted(event.items()))
            signature = hmac.new(b"vnp-fixture", query.encode(), "sha512").hexdigest() if valid else "bad"
            return webhook.get(f"/api/v1/payments/vnpay/ipn/?{query}&vnp_SecureHash={signature}").json()["RspCode"]

        self.assertEqual(ipn(values, valid=False), "97")
        self.assertEqual(ipn({**values, "vnp_Amount": "100"}), "04")
        self.assertEqual(DonHang.objects.get(pk=order_id).trang_thai_don_hang_id, "CHO_THANH_TOAN")
        self.assertEqual(ipn(values), "00")
        self.assertEqual(ipn(values), "00")
        self.assertEqual(DonHang.objects.get(pk=order_id).trang_thai_don_hang_id, "CHO_XAC_NHAN")
        self.assertEqual(ThanhToan.objects.get(pk=payment["thanh_toan_id"]).ma_giao_dich_doi_tac, "4001209")

    @override_settings(
        MOC_VNPAY={"tmn_code": "MOC00001", "hash_secret": "vnp-fixture"},
        MOC_PAYMENT_PUBLIC_ORIGIN="https://moc.example",
    )
    def test_vnpay_query_requires_signature_and_preserves_pending_checkout(self):
        order_id = self.buy(channel="TRUC_TUYEN")["don_hang_id"]
        start = {"nha_cung_cap": "VNPAY", "khoa_chong_trung": str(uuid4())}
        payment = self.api("post", f"orders/{order_id}/payments", start, status=201)
        checkout = parse_qs(urlsplit(payment["checkout_url"]).query)
        route = f"payments/{payment['thanh_toan_id']}"
        event = dict(zip(
            ("vnp_ResponseId", "vnp_Command", "vnp_ResponseCode", "vnp_Message", "vnp_TmnCode",
             "vnp_TxnRef", "vnp_Amount", "vnp_BankCode", "vnp_PayDate", "vnp_TransactionNo",
             "vnp_TransactionType", "vnp_TransactionStatus", "vnp_OrderInfo", "vnp_PromotionCode", "vnp_PromotionAmount"),
            ("Q-123", "querydr", "00", "Success", "MOC00001", checkout["vnp_TxnRef"][0],
             checkout["vnp_Amount"][0], "NCB", "20261216090112", "4001210", "01", "00", "Moc", "", ""),
        ))
        with patch("banhang.services.gateways.vnpay.post_json", return_value={**event, "vnp_SecureHash": "bad"}) as call:
            pending = self.api("post", route)
            self.assertEqual(pending["trang_thai"], "CHO_KET_QUA")
            self.assertEqual(pending["checkout_url"], payment["checkout_url"])
            self.assertEqual(call.call_args.args[1]["vnp_TransactionDate"], checkout["vnp_CreateDate"][0])
        signature = hmac.new(b"vnp-fixture", "|".join(event.values()).encode(), "sha512").hexdigest()
        with patch("banhang.services.gateways.vnpay.post_json", return_value={**event, "vnp_SecureHash": signature}):
            self.assertEqual(self.api("post", route)["trang_thai"], "THANH_CONG")

    @override_settings(
        MOC_ZALOPAY={"app_id": "48", "key1": "create-key", "key2": "notify-key"},
        MOC_PAYMENT_PUBLIC_ORIGIN="https://moc.example",
    )
    def test_zalopay_sandbox_create_and_signed_callback(self):
        order_id = self.buy(channel="TRUC_TUYEN")["don_hang_id"]
        self.assertIn("ZALOPAY", {item["nha_cung_cap"] for item in self.api("get", "payment-methods")})
        with patch("banhang.services.gateways.zalopay.post_json", return_value={
            "return_code": 1, "order_url": "https://sbgateway.zalopay.vn/test",
        }) as call:
            payment = self.api("post", f"orders/{order_id}/payments", {
                "nha_cung_cap": "ZALOPAY", "khoa_chong_trung": str(uuid4()),
            }, status=201)
        endpoint, fields = call.call_args.args
        self.assertEqual(endpoint, "https://sb-openapi.zalopay.vn/v2/create")
        self.assertEqual(payment["checkout_url"], "https://sbgateway.zalopay.vn/test")
        signed_data = "|".join(str(fields[name]) for name in (
            "app_id", "app_trans_id", "app_user", "amount", "app_time", "embed_data", "item",
        ))
        self.assertEqual(fields["mac"], hmac.new(b"create-key", signed_data.encode(), "sha256").hexdigest())
        self.assertEqual(fields["callback_url"], "https://moc.example/api/v1/payments/zalopay/callback/")
        self.assertEqual(fields["amount"], int(Decimal(payment["so_tien"])))
        event = json.dumps({"app_id": 48, "app_trans_id": fields["app_trans_id"], "amount": fields["amount"], "zp_trans_id": 67891})
        signature = hmac.new(b"notify-key", event.encode(), "sha256").hexdigest()
        webhook = Client(enforce_csrf_checks=True)
        path = "/api/v1/payments/zalopay/callback/"
        payload = {"data": event, "type": 1, "mac": "bad"}
        self.assertEqual(webhook.post(path, payload, content_type="application/json").json()["return_code"], -1)
        payload["mac"] = signature
        self.assertEqual(webhook.post(path, payload, content_type="application/json").json()["return_code"], 1)
        self.assertEqual(webhook.post(path, payload, content_type="application/json").json()["return_code"], 1)
        self.assertEqual(DonHang.objects.get(pk=order_id).trang_thai_don_hang_id, "CHO_XAC_NHAN")

    def _zalopay_checkout_return(self):
        order_id = self.buy(channel="TRUC_TUYEN")["don_hang_id"]
        path = f"orders/{order_id}/payments"
        with patch("banhang.services.gateways.zalopay.post_json", return_value={
            "return_code": 1, "order_url": "https://sbgateway.zalopay.vn/test",
        }) as create:
            payment = self.api("post", path, {"nha_cung_cap": "ZALOPAY", "khoa_chong_trung": str(uuid4())}, status=201)
        fields = create.call_args.args[1]
        payment_id = payment["thanh_toan_id"]
        self.assertEqual(json.loads(fields["embed_data"])["redirecturl"],
                         f"https://moc.example/payment/{order_id}/?gateway_return=1&payment_id={payment_id}")
        returned = {"appid": "554", "apptransid": fields["app_trans_id"], "pmcid": "38", "bankcode": "",
                    "amount": str(fields["amount"]), "discountamount": "0", "status": "-49"}
        returned["checksum"] = hmac.digest(b"notify-key", "|".join(returned.values()).encode(), "sha256").hex()
        return order_id, f"payments/{payment_id}", returned

    @override_settings(
        MOC_ZALOPAY={"app_id": "554", "key1": "create-key", "key2": "notify-key"},
        MOC_MOMO={"partner_code": "fixture-partner", "access_key": "fixture-access", "secret_key": "fixture-secret"},
        MOC_PAYMENT_PUBLIC_ORIGIN="https://moc.example", MOC_PAYMENT_QUERY_ONLY=True,
    )
    def test_zalopay_verified_cancel_allows_momo_on_same_order(self):
        order_id, route, returned = self._zalopay_checkout_return()
        self.login(self.other)
        self.api("post", route, {"zalopay_return": returned}, status=404)
        self.login(self.customer)
        pending = {"return_code": 3, "sub_return_code": 0, "is_processing": True}
        with patch("banhang.services.gateways.zalopay.post_json", side_effect=[pending, pending, {"return_code": 1}]) as call:
            invalid = self.api("post", route, {"zalopay_return": {**returned, "checksum": "bad"}})
            self.assertFalse(invalid["da_thoat_zalopay"])
            self.assertFalse(invalid["khach_huy"])
            cancelled = self.api("post", route, {"zalopay_return": returned})
        self.assertEqual([item.args[0].rsplit("/", 1)[1] for item in call.call_args_list], ["query", "query", "cancel"])
        cancel_fields = call.call_args.args[1]
        self.assertEqual(cancel_fields["app_trans_id"], returned["apptransid"])
        signed_data = f"554|{returned['apptransid']}|create-key"
        self.assertEqual(cancel_fields["mac"], hmac.digest(b"create-key", signed_data.encode(), "sha256").hex())
        self.assertTrue(cancelled["khach_huy"])
        self.assertEqual(cancelled["trang_thai"], "THAT_BAI")
        self.assertNotIn("checkout_url", cancelled)
        self.assertEqual(DonHang.objects.get(pk=order_id).trang_thai_don_hang_id, "CHO_THANH_TOAN")
        key = uuid4()
        with patch("banhang.services.payment_gateways._post", return_value={
            "partnerCode": "fixture-partner", "orderId": f"MOC-{key.hex}", "requestId": str(key),
            "resultCode": 0, "payUrl": "https://test-payment.momo.vn/checkout",
        }):
            next_payment = self.api("post", f"orders/{order_id}/payments", {
                "nha_cung_cap": "MOMO", "khoa_chong_trung": str(key),
            }, status=201)
        self.assertEqual(next_payment["trang_thai"], "CHO_KET_QUA")
        self.assertEqual(ThanhToan.objects.get(pk=next_payment["thanh_toan_id"]).don_hang_id, order_id)

    @override_settings(
        MOC_ZALOPAY={"app_id": "554", "key1": "create-key", "key2": "notify-key"},
        MOC_PAYMENT_PUBLIC_ORIGIN="https://moc.example", MOC_PAYMENT_QUERY_ONLY=True,
    )
    def test_zalopay_rechecks_unconfirmed_cancel_on_same_attempt(self):
        order_id, route, returned = self._zalopay_checkout_return()
        with patch("banhang.services.gateways.zalopay.post_json", side_effect=[
            {"return_code": 3, "is_processing": True}, payment_gateways.GatewayUnknown,
        ]):
            waiting = self.api("post", route, {"zalopay_return": returned})
        self.assertTrue(waiting["da_thoat_zalopay"])
        self.assertNotIn("checkout_url", waiting)
        retry = self.api("post", f"orders/{order_id}/payments", {
            "nha_cung_cap": "ZALOPAY", "khoa_chong_trung": str(uuid4()),
        }, status=409)
        self.assertEqual(retry["code"], "payment_pending")
        with patch("banhang.services.gateways.zalopay.post_json", return_value={
            "return_code": 4, "sub_return_code": 0, "is_processing": False,
        }) as query:
            cancelled = self.api("post", route)
        query.assert_called_once()
        self.assertEqual(cancelled["trang_thai"], "THAT_BAI")
        self.assertTrue(cancelled["khach_huy"])

    @override_settings(
        MOC_ZALOPAY={"app_id": "554", "key1": "create-key", "key2": "notify-key"},
        MOC_PAYMENT_PUBLIC_ORIGIN="https://moc.example", MOC_PAYMENT_QUERY_ONLY=True,
    )
    def test_zalopay_unpaid_return_preserves_a_confirmed_charge(self):
        order_id, route, returned = self._zalopay_checkout_return()
        with patch("banhang.services.gateways.zalopay.post_json", return_value={
            "return_code": 1, "is_processing": False, "amount": int(returned["amount"]), "zp_trans_id": 67901,
        }) as query:
            confirmed = self.api("post", route, {"zalopay_return": returned})
        query.assert_called_once()
        self.assertEqual(confirmed["trang_thai"], "THANH_CONG")
        self.assertFalse(confirmed["da_thoat_zalopay"])
        self.assertEqual(DonHang.objects.get(pk=order_id).trang_thai_don_hang_id, "CHO_XAC_NHAN")

    @override_settings(
        MOC_ZALOPAY={"app_id": "48", "key1": "create-key", "key2": "notify-key"},
        MOC_PAYMENT_PUBLIC_ORIGIN="https://moc.example",
    )
    def test_zalopay_qr_only_requires_hosted_checkout(self):
        order_id = self.buy(channel="TRUC_TUYEN")["don_hang_id"]
        # A sandbox application can return an EMV payload instead of an HTTPS checkout.
        sandbox_qr = "00020101021226520010vn.zalopay0106180005020300103"
        with patch("banhang.services.gateways.zalopay.post_json", return_value={
            "return_code": 1, "order_url": sandbox_qr, "qr_code": sandbox_qr,
        }):
            error = self.api("post", f"orders/{order_id}/payments", {
                "nha_cung_cap": "ZALOPAY", "khoa_chong_trung": str(uuid4()),
            }, status=409)
        self.assertEqual(error["code"], "hosted_checkout_unavailable")
        self.assertEqual(ThanhToan.objects.get(don_hang_id=order_id).trang_thai, "THAT_BAI")

    @override_settings(
        DEBUG=True, ALLOWED_HOSTS=["127.0.0.1"],
        MOC_PAYMENT_LOCAL_DEMO_ORIGIN="http://127.0.0.1:8001", MOC_PAYMENT_PUBLIC_ORIGIN="",
        MOC_MOMO={"partner_code": "fixture-partner", "access_key": "fixture-access", "secret_key": "fixture-secret"},
        MOC_ZALOPAY={"app_id": "553", "key1": "fixture-key", "key2": ""},
    )
    def test_local_demo_redirects_to_momo_and_verifies_cancellation(self):
        self.client = Client(HTTP_HOST="127.0.0.1")
        self.login(self.customer)
        methods = {row["nha_cung_cap"]: row for row in self.api("get", "payment-methods")}
        self.assertTrue(methods["MOMO"]["sandbox_cuc_bo"])
        self.assertTrue(methods["MOMO"]["co_the_bat_dau"])
        self.assertTrue(methods["ZALOPAY"]["sandbox_cuc_bo"])
        self.assertFalse(methods["ZALOPAY"]["co_the_bat_dau"])
        self.assertNotIn("VNPAY", methods)
        self.assertEqual(self.api("post", "payments/momo/ipn", status=403)["code"], "demo_query_only")
        self.assertEqual(self.api("post", "payments/zalopay/callback", status=403)["code"], "demo_query_only")
        order_id = self.buy(channel="TRUC_TUYEN")["don_hang_id"]
        self.assertEqual(self.api("post", f"orders/{order_id}/payments", {
            "nha_cung_cap": "ZALOPAY", "khoa_chong_trung": str(uuid4()),
        }, status=409)["code"], "hosted_checkout_unavailable")
        key = uuid4()
        with patch("banhang.services.payment_gateways._post", return_value={
            "partnerCode": "fixture-partner", "orderId": f"MOC-{key.hex}", "requestId": str(key),
            "resultCode": 0, "payUrl": "https://test-payment.momo.vn/checkout", "qrCodeUrl": "momo://app?action=payWithApp",
        }) as call:
            payment = self.api("post", f"orders/{order_id}/payments", {
                "nha_cung_cap": "MOMO", "khoa_chong_trung": str(key),
            }, status=201)
        sent = call.call_args.args[1]
        pid = payment["thanh_toan_id"]
        path = f"/payment/{order_id}/momo-return/{pid}/"
        self.assertEqual(sent["redirectUrl"], "http://127.0.0.1:8001" + path)
        self.assertEqual(sent["ipnUrl"], "https://mocfashion.example/api/v1/payments/momo/ipn/")
        self.assertEqual(payment["checkout_url"], "https://test-payment.momo.vn/checkout")
        self.assertNotIn("qr_url", payment)
        returned = self.client.get(path + "?resultCode=0&transId=123")
        self.assertRedirects(returned, f"/payment/{order_id}/?gateway_return=1&payment_id={pid}", fetch_redirect_response=False)
        self.assertEqual(ThanhToan.objects.get(pk=pid).trang_thai, "CHO_KET_QUA")
        self.assertEqual(DonHang.objects.get(pk=order_id).trang_thai_don_hang_id, "CHO_THANH_TOAN")

        def cancelled(action, values):
            self.assertEqual(action, "query")
            return {**values, "resultCode": 1006, "amount": sent["amount"], "transId": 0}

        with patch("banhang.services.payment_gateways._post", side_effect=cancelled):
            state = self.api("post", f"payments/{pid}")
        self.assertEqual(state["trang_thai"], "THAT_BAI")
        self.assertTrue(state["khach_huy"])
        self.assertEqual(DonHang.objects.get(pk=order_id).trang_thai_don_hang_id, "CHO_THANH_TOAN")
        with override_settings(ALLOWED_HOSTS=["*"]):
            self.assertNotIn("MOMO", payment_gateways.available())
            self.assertNotIn("ZALOPAY", payment_gateways.available())

    @override_settings(
        MOC_PAYMENT_PUBLIC_ORIGIN="https://moc.example", MOC_PAYMENT_QUERY_ONLY=True,
        MOC_MOMO={"partner_code": "fixture-partner", "access_key": "fixture-access", "secret_key": "fixture-secret"},
        MOC_ZALOPAY={"app_id": "554", "key1": "fixture-key", "key2": ""},
    )
    def test_public_sandbox_enables_hosted_wallets_in_query_only_mode(self):
        methods = {row["nha_cung_cap"]: row for row in self.api("get", "payment-methods")}
        for provider in ("MOMO", "ZALOPAY"):
            self.assertTrue(methods[provider]["co_the_bat_dau"])
            self.assertFalse(methods[provider]["sandbox_cuc_bo"])
        self.assertEqual(self.api("post", "payments/momo/ipn", status=403)["code"], "demo_query_only")
        self.assertEqual(self.api("post", "payments/zalopay/callback", status=403)["code"], "demo_query_only")

    @override_settings(
        MOC_SHOPEEPAY={
            "client_id": "sp-client", "secret_key": "shopee-fixture", "merchant_ext_id": "moc", "store_ext_id": "hq",
        },
        MOC_PAYMENT_PUBLIC_ORIGIN="https://moc.example",
    )
    def test_shopeepay_signed_body_and_merchant(self):
        order_id = self.buy(channel="TRUC_TUYEN")["don_hang_id"]
        key = str(uuid4())
        with patch("banhang.services.gateways.shopeepay.post_json", return_value={
            "request_id": key, "errcode": 0, "redirect_url_http": "https://vn.shp.ee/checkout",
        }) as call:
            payment = self.api("post", f"orders/{order_id}/payments", {
                "nha_cung_cap": "SHOPEEPAY", "khoa_chong_trung": key,
            }, status=201)
        endpoint, fields = call.call_args.args
        self.assertEqual(endpoint, "https://api.uat.wallet.airpay.vn/v3/merchant-host/order/create")
        self.assertEqual(fields["amount"], int(Decimal(payment["so_tien"]) * 100))
        self.assertEqual(fields["currency"], "VND")
        self.assertEqual(payment["checkout_url"], "https://vn.shp.ee/checkout")

        def signature(raw):
            return base64.b64encode(hmac.digest(b"shopee-fixture", raw, "sha256")).decode()

        sample_body = json.dumps(fields, separators=(",", ":")).encode()
        self.assertEqual(call.call_args.kwargs["headers"](sample_body)["X-Airpay-Req-H"], signature(sample_body))
        event = {
            "amount": fields["amount"], "merchant_ext_id": "moc", "store_ext_id": "hq",
            "reference_id": fields["payment_reference_id"], "transaction_type": 13,
            "transaction_status": 3, "transaction_sn": "9052118087833",
        }
        webhook = Client(enforce_csrf_checks=True)

        def notify(event, valid=True):
            raw = json.dumps(event, indent=2).encode()
            return webhook.post("/api/v1/payments/shopeepay/callback/", raw, content_type="application/json",
                                HTTP_X_AIRPAY_REQ_H=signature(raw) if valid else "bad").json()["errcode"]

        self.assertEqual(notify(event, valid=False), 1)
        self.assertEqual(notify({**event, "store_ext_id": "another-store"}), 1)
        self.assertEqual(notify({**event, "amount": fields["amount"] // 100}), 1)
        self.assertEqual(DonHang.objects.get(pk=order_id).trang_thai_don_hang_id, "CHO_THANH_TOAN")
        self.assertEqual(notify(event), 0)
        self.assertEqual(notify(event), 0)
        self.assertEqual(DonHang.objects.get(pk=order_id).trang_thai_don_hang_id, "CHO_XAC_NHAN")

