from django.utils import timezone

from banhang.models import LichSuDonHang, ThanhToan, TraoDoiHoTro, YeuCauHuyDon
from banhang.services import accounts, catalog, orders, payments, reviews


def fields(obj, *names):
    return {name: getattr(obj, name) for name in names}


def profile(data):
    return fields(data, "thong_tin_ca_nhan_id", "ho_ten", "ngay_sinh", "dia_chi", "anh_dai_dien_url",
                  "email_lien_he", "so_dien_thoai_lien_he", "la_mac_dinh") if data else None


def order_summary(order):
    return fields(order, "don_hang_id", "ma_don_hang", "dat_luc", "trang_thai_don_hang_id",
                  "kenh_thanh_toan", "phi_van_chuyen", "het_han_giu_hang_luc")


def order_detail(order):
    data = order_summary(order)
    lines = list(orders.order_lines(order).select_related("bien_the_san_pham__san_pham", "danhgia"))
    now = timezone.now()
    items = [{
        **fields(line, "chi_tiet_don_hang_id", "bien_the_san_pham_id", "so_luong", "don_gia_ban_dau", "tien_giam",
                 "so_luong_dang_giu"),
        "san_pham_id": line.bien_the_san_pham.san_pham_id,
        "ten_san_pham": line.bien_the_san_pham.san_pham.ten_san_pham, "sku": line.bien_the_san_pham.sku,
        "mau_sac": line.bien_the_san_pham.mau_sac, "kich_co": line.bien_the_san_pham.kich_co,
        "danh_gia_id": line.danhgia.pk if hasattr(line, "danhgia") else None,
        "danh_gia": review(line.danhgia) if hasattr(line, "danhgia") and line.danhgia.trang_thai == "HIEN_THI" else None,
        "danh_gia_co_the_sua_xoa": order.trang_thai_don_hang_id == "HOAN_THANH" and hasattr(line, "danhgia")
        and line.danhgia.trang_thai == "HIEN_THI" and reviews.edit_window_open(line.danhgia, now),
    } for line in lines]
    cancellations = YeuCauHuyDon.objects.filter(don_hang=order).order_by("-gui_luc", "-pk")
    payment_query = ThanhToan.objects.filter(don_hang=order).order_by("-tao_luc", "-pk")
    history = LichSuDonHang.objects.filter(don_hang=order).order_by("chuyen_trang_thai_luc", "pk")
    data.update(
        giao_nhan=profile(order.thong_tin_ca_nhan), items=items,
        phuong_thuc_van_chuyen=order.phuong_thuc_van_chuyen, ghi_chu=order.ghi_chu,
        tong_tien=catalog.money(order.phi_van_chuyen + sum(
            line.so_luong * line.don_gia_ban_dau - line.tien_giam for line in lines
        )),
        thanh_toan=[payments.public(payment, include_navigation=False) for payment in payment_query],
        yeu_cau_huy=list(cancellations.values("yeu_cau_huy_don_id", "ly_do", "gui_luc", "trang_thai",
                                      "xu_ly_luc", "ly_do_tu_choi")),
        lich_su=list(history.values("trang_thai_truoc_id", "trang_thai_sau_id", "chuyen_trang_thai_luc", "ghi_chu")),
    )
    return data


def review(item, *, author=False):
    data = fields(item, "danh_gia_id", "chi_tiet_don_hang_id", "so_sao", "noi_dung", "tao_luc",
                  "cap_nhat_luc", "trang_thai")
    data["anh"] = [fields(image, "thu_tu", "url", "mo_ta_anh") for image in item.anhdanhgia_set.all()]
    if author:
        line = item.chi_tiet_don_hang
        order = line.don_hang
        data.update(
            nguoi_gui=item.ten_ho_so or "Khách hàng", don_hang_id=order.pk, ma_don_hang=order.ma_don_hang,
            bien_the_san_pham_id=line.bien_the_san_pham_id, san_pham_id=line.bien_the_san_pham.san_pham_id,
            ten_san_pham=line.bien_the_san_pham.ten_hien_thi,
        )
    return data


def movement(entry):
    return fields(entry, "bien_dong_kho_id", "bien_the_san_pham_id", "don_hang_id", "loai", "chenh_lech",
                  "ghi_so_luc", "nguoi_thao_tac_id", "ly_do")


def ticket(item, *, detail=False):
    result = fields(item, "yeu_cau_ho_tro_id", "loai", "chu_de", "gui_luc", "trang_thai", "don_hang_id",
                    "bien_the_san_pham_id", "nguoi_xu_ly_id")
    if detail:
        contact = item.thong_tin_ca_nhan
        account = contact.tai_khoan
        details = profile(contact)
        if account:
            current = accounts.active_profiles(account, "CA_NHAN").first()
            details.update(
                ho_ten=current.ho_ten if current else contact.ho_ten,
                email_lien_he=account.email, so_dien_thoai_lien_he=account.so_dien_thoai,
            )
        result.update(noi_dung=item.noi_dung, lien_he=details)
        result["trao_doi"] = list(TraoDoiHoTro.objects.filter(yeu_cau_ho_tro=item).order_by("tao_luc", "pk").values(
            "trao_doi_ho_tro_id", "noi_dung", "tao_luc", "ben_gui", "trang_thai_gui",
        ))
    return result


def reply(item):
    return fields(item, "trao_doi_ho_tro_id", "noi_dung", "tao_luc", "ben_gui", "trang_thai_gui")


def task(item):
    result = fields(item, "cong_viec_id", "ten_cong_viec", "noi_dung", "nguoi_tao_id",
                    "nguoi_duoc_giao_id", "tao_luc", "den_han_luc", "trang_thai")
    result.update(phien_ban=bytes(item.phien_ban).hex())
    return result

