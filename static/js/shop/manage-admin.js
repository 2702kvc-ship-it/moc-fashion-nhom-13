import { allPages, get, patch, post, remove, uploadImage } from "./api.js";
import {
  action, area, badge, bindForm, check, choice, confirm, dialog, errorBox, esc, field, go, heading, imageInput, link,
  localDateTime, money, mount, options, pager, params, photo, primary, refresh, ROLE, table, time, value,
} from "./ui.js";
import { listen } from "./ui.js";

const editButton = id => action("Chỉnh sửa", 'data-edit="' + id + '"', "text-btn");
const titleTools = title => action(title, 'data-edit="new"', "primary");

function filter(search, choices = "", title = "Tìm kiếm") {
  return '<form method="get" class="panel shop-filterbar">' + field(title, "q", search.q, "search") +
    choices + primary("Lọc") + "</form>";
}

function formDialog(title, fields, handler) {
  dialog(title, '<form id="admin-edit-form">' + fields + errorBox + '<div class="actions end">' +
    primary("Lưu thay đổi") + "</div></form>", () => bindForm("#admin-edit-form", handler));
}

const productStates = ["DANG_BAN", "NGUNG_BAN"];

function productDialog(item, categories) {
  const id = item.san_pham_id;
  const categoryOptions = categories.map(category => [category.danh_muc_id, category.ten_danh_muc]);
  formDialog(id ? "Sửa mẫu sản phẩm" : "Thêm mẫu sản phẩm",
    field("Tên mẫu sản phẩm", "ten_san_pham", item.ten_san_pham, "text", 'required maxlength="250"') +
    '<div class="form-grid">' +
    choice("Danh mục", "danh_muc_id", [["", "Chọn danh mục"], ...categoryOptions], item.danh_muc_id, "required") +
    field("Thương hiệu", "thuong_hieu", item.thuong_hieu, "text", 'maxlength="100"') +
    choice("Trạng thái", "trang_thai", options(productStates), item.trang_thai || "DANG_BAN") + "</div>" +
    area("Mô tả chung và chất liệu", "mo_ta", item.mo_ta, 'maxlength="10000"'), async data => {
      const body = {
        ten_san_pham: value(data, "ten_san_pham"), danh_muc_id: Number(data.get("danh_muc_id")),
        mo_ta: value(data, "mo_ta") || null, thuong_hieu: value(data, "thuong_hieu") || null,
        trang_thai: value(data, "trang_thai"),
      };
      if (id) {
        await patch("management/products/" + id, { ...body, phien_ban: item.phien_ban });
        refresh("Đã lưu mẫu sản phẩm.");
      } else {
        const product = await post("management/products", body);
        go("/manage/products/" + product.san_pham_id + "/", "Đã tạo mẫu. Thêm ít nhất một biến thể để mở bán.");
      }
    });
}

function variantDialog(parent, item, promos) {
  const id = item.bien_the_san_pham_id;
  const urlsBefore = item.anh?.map(image => image.url).join("\n") || "";
  const root = "management/products/" + parent.san_pham_id + "/variants";
  formDialog(id ? "Sửa biến thể" : "Thêm biến thể",
    '<div class="form-grid">' + field("SKU", "sku", item.sku, "text", 'required maxlength="30"') +
    field("Màu sắc", "mau_sac", item.mau_sac, "text", 'required maxlength="80"') +
    field("Kích cỡ", "kich_co", item.kich_co, "text", 'required maxlength="30"') +
    field("Giá bán (₫)", "gia_ban", item.gia_ban, "number", 'required min="0" step="0.01"') +
    field("Ngưỡng cảnh báo tồn", "nguong_canh_bao", item.nguong_canh_bao ?? 5, "number", 'required min="0" max="1000000"') +
    choice("Trạng thái", "trang_thai", options(productStates), item.trang_thai || "DANG_BAN") +
    choice("Khuyến mãi", "khuyen_mai_id", [["", "Không gắn chương trình"], ...promos.map(row => [row.khuyen_mai_id, row.ten_chuong_trinh])],
      item.khuyen_mai_id) + "</div>" +
    (!id ? field("Tồn ban đầu", "ton_ban_dau", 0, "number", 'required min="0" max="1000000"') : "") +
    area("Mô tả riêng (tùy chọn)", "mo_ta", item.mo_ta, 'maxlength="10000"') +
    area("URL ảnh (mỗi dòng một ảnh)", "urls", urlsBefore, 'rows="3"') +
    imageInput("Tải thêm ảnh", "photos", true), async data => {
      const urls = value(data, "urls").split(/\r?\n/).map(url => url.trim()).filter(Boolean);
      const files = data.getAll("photos").filter(file => file.size);
      if (urls.length + files.length > 20) throw new Error("Tối đa 20 ảnh cho một biến thể.");
      const values = {
        sku: value(data, "sku"), mau_sac: value(data, "mau_sac"), kich_co: value(data, "kich_co"),
        gia_ban: value(data, "gia_ban"), mo_ta: value(data, "mo_ta") || null,
        nguong_canh_bao: Number(data.get("nguong_canh_bao")), trang_thai: value(data, "trang_thai"),
        khuyen_mai_id: Number(data.get("khuyen_mai_id")) || null,
      };
      if (!id || files.length || urls.join("\n") !== urlsBefore) {
        values.anh = [...urls, ...(await Promise.all(files.map(uploadImage)))].map(url => ({
          url, mo_ta_anh: item.anh?.find(image => image.url === url)?.mo_ta_anh || null,
        }));
      }
      if (id) await patch(root + "/" + id, { ...values, phien_ban: item.phien_ban });
      else await post(root, { ...values, ton_ban_dau: Number(data.get("ton_ban_dau")) });
      refresh("Đã lưu biến thể.");
    });
}

async function productAdminDetail(id, categories) {
  const item = await get("management/products/" + id);
  return mount(link("← Danh sách mẫu sản phẩm", "/manage/products/", "text-link") +
    heading(item.ten_san_pham, [item.ten_danh_muc, item.thuong_hieu].filter(Boolean).join(" · "),
      action("Sửa mẫu", "data-edit-parent")) +
    '<div class="panel"><div class="row-between"><h2>Biến thể theo màu và kích cỡ</h2>' +
    action("Thêm biến thể", 'data-edit-variant="new"', "primary") + "</div>" +
    table(["SKU", "Màu sắc", "Kích cỡ", "Giá bán", "Tồn", "Đang giữ", "Khả dụng", "Trạng thái", ""],
      item.bien_the.map(row => [esc(row.sku), esc(row.mau_sac), esc(row.kich_co), money(row.gia_ban),
        row.ton_thuc_te, row.dang_giu, row.kha_dung, badge(row.trang_thai),
        '<div class="actions">' + action("Sửa", 'data-edit-variant="' + row.bien_the_san_pham_id + '"', "text-btn") +
        (row.trang_thai === "DANG_BAN" ? action("Ẩn", 'data-hide-variant="' + row.bien_the_san_pham_id + '"', "text-btn danger-text") : "") +
        link("Kho", "/manage/inventory/" + row.bien_the_san_pham_id + "/", "text-link") + "</div>"]),
      "Mẫu chưa có biến thể") + "</div>", () => {
    listen("[data-edit-parent]", () => productDialog(item, categories));
    listen("[data-edit-variant]", async button => {
      const variant = item.bien_the.find(row => row.bien_the_san_pham_id === Number(button.dataset.editVariant)) || {};
      variantDialog(item, variant, await allPages("management/promotions"));
    });
    listen("[data-hide-variant]", button => confirm("Ẩn biến thể?", "Biến thể sẽ ngừng nhận đơn mới.", async () => {
      const row = item.bien_the.find(item => item.bien_the_san_pham_id === Number(button.dataset.hideVariant));
      await remove("management/products/" + id + "/variants/" + row.bien_the_san_pham_id, { phien_ban: row.phien_ban });
      refresh("Đã ẩn biến thể.");
    }, "Ẩn biến thể"));
  });
}

export async function productsAdmin(id) {
  const categories = await allPages("management/categories");
  if (id) return productAdminDetail(id, categories);
  const search = params();
  const page = await get("management/products", search);
  const catOptions = categories.map(item => [item.danh_muc_id, item.ten_danh_muc]);
  return mount(heading("Sản phẩm", "Mỗi mẫu có thể chứa nhiều biến thể.", titleTools("Thêm mẫu sản phẩm")) +
    filter(search, choice("Danh mục", "danh_muc_id", [["", "Tất cả danh mục"], ...catOptions], search.danh_muc_id) +
      choice("Trạng thái", "trang_thai", options(productStates, "Tất cả trạng thái"), search.trang_thai), "Tên mẫu, SKU hoặc thương hiệu") +
    table(["Mẫu sản phẩm", "Danh mục", "Biến thể", "Giá thấp nhất", "Trạng thái", ""], page.items.map(item => [
      '<div class="admin-product-cell">' + photo(item.anh[0]?.url, "") + "<b>" + esc(item.ten_san_pham) + "</b></div>",
      esc(item.ten_danh_muc), item.so_bien_the, item.gia_thap_nhat === null ? "—" : money(item.gia_thap_nhat),
      badge(item.trang_thai), '<div class="actions">' + link("Quản lý biến thể", "/manage/products/" + item.san_pham_id + "/", "text-link") +
      (item.trang_thai === "DANG_BAN" ? action("Ẩn mẫu", 'data-hide="' + item.san_pham_id + '"', "text-btn danger-text") : "") + "</div>",
    ])) + pager(page), () => {
    listen("[data-edit]", () => productDialog({}, categories));
    listen("[data-hide]", button => confirm("Ẩn mẫu sản phẩm?", "Các biến thể của mẫu sẽ ngừng nhận đơn mới.", async () => {
      const item = page.items.find(product => product.san_pham_id === Number(button.dataset.hide));
      await remove("management/products/" + item.san_pham_id, { phien_ban: item.phien_ban });
      refresh("Đã ẩn mẫu sản phẩm.");
    }, "Ẩn mẫu"));
  });
}


export async function categoriesAdmin() {
  const search = params();
  const page = await get("management/categories", search);
  return mount(heading("Danh mục", "", titleTools("Thêm danh mục")) + filter(search, "", "Tên danh mục") +
    table(["Danh mục", "Mô tả", "Hiển thị", ""], page.items.map(item => [
      esc(item.ten_danh_muc), esc(item.mo_ta || "—"), item.dang_hoat_dong ? badge("HOAT_DONG", "Đang hiển thị") : badge("NGUNG_BAN", "Đã tắt"),
      '<div class="actions">' + editButton(item.danh_muc_id) +
      action("Xóa", 'data-delete="' + item.danh_muc_id + '"', "text-btn danger-text") + "</div>",
    ])) + pager(page), () => {
    listen("[data-edit]", button => {
      const item = page.items.find(category => category.danh_muc_id === Number(button.dataset.edit)) || {};
      formDialog(item.danh_muc_id ? "Sửa danh mục" : "Thêm danh mục",
        field("Tên danh mục", "ten_danh_muc", item.ten_danh_muc, "text", 'required maxlength="150"') +
        area("Mô tả", "mo_ta", item.mo_ta, 'maxlength="1000"') +
        check("Hiển thị ở cửa hàng", "dang_hoat_dong", item.dang_hoat_dong ?? true), async data => {
          const payload = { ten_danh_muc: value(data, "ten_danh_muc"), mo_ta: value(data, "mo_ta") || null,
            dang_hoat_dong: data.has("dang_hoat_dong") };
          if (item.danh_muc_id) await patch("management/categories/" + item.danh_muc_id, payload);
          else await post("management/categories", payload);
          refresh("Đã lưu danh mục.");
        });
    });
    listen("[data-delete]", button => confirm("Xóa danh mục?", "Chỉ danh mục chưa có sản phẩm mới có thể xóa.", async () => {
      await remove("management/categories/" + button.dataset.delete);
      refresh("Đã xóa danh mục.");
    }, "Xóa danh mục"));
  });
}

export async function accountsAdmin(current) {
  const search = params();
  const states = ["HOAT_DONG", "CHO_XAC_NHAN", "KHOA", "VO_HIEU"];
  const page = await get("management/accounts", search);
  return mount(heading("Tài khoản", "Tạo tài khoản, phân quyền và quản lý truy cập.", titleTools("Thêm tài khoản")) +
    filter(search, choice("Vai trò", "vai_tro", options(Object.keys(ROLE), "Tất cả vai trò"), search.vai_tro) +
      choice("Trạng thái", "trang_thai", options(states, "Tất cả trạng thái"), search.trang_thai), "Email hoặc số điện thoại") +
    table(["Email", "Số điện thoại", "Vai trò", "Trạng thái", ""], page.items.map(item => [
      esc(item.email), esc(item.so_dien_thoai), esc(ROLE[item.vai_tro]), badge(item.trang_thai),
      '<div class="actions">' + editButton(item.tai_khoan_id) + (item.tai_khoan_id !== current.tai_khoan_id && item.trang_thai !== "VO_HIEU" ?
        action("Vô hiệu", 'data-disable="' + item.tai_khoan_id + '"', "text-btn danger-text") : "") + "</div>",
    ])) + pager(page), () => {
    listen("[data-edit]", async button => {
      const id = button.dataset.edit;
      const updating = id !== "new";
      const detail = updating ? await get("management/accounts/" + id) : {};
      const item = detail.account || {};
      formDialog(updating ? "Sửa tài khoản" : "Tạo tài khoản",
        field("Họ và tên", "ho_ten", detail.ho_so?.ho_ten, "text", 'required maxlength="150"') +
        '<div class="form-grid">' + field("Email", "email", item.email, "email", 'required maxlength="254"') +
        field("Số điện thoại", "so_dien_thoai", item.so_dien_thoai, "tel", 'required maxlength="20"') + "</div>" +
        '<div class="form-grid">' + choice("Vai trò", "vai_tro", options(Object.keys(ROLE)), item.vai_tro || "KHACH_HANG") +
        (updating ? choice("Trạng thái", "trang_thai", options(states), item.trang_thai) : "") + "</div>" +
        field(updating ? "Mật khẩu mới (để trống nếu giữ nguyên)" : "Mật khẩu", "mat_khau", "", "password",
          'minlength="8" maxlength="128" autocomplete="new-password" ' + (updating ? "" : "required")) +
        field("Xác nhận mật khẩu", "xac_nhan_mat_khau", "", "password", 'maxlength="128" autocomplete="new-password" ' +
          (updating ? "" : "required")),
      async data => {
        const payload = {
          ho_ten: value(data, "ho_ten"), email: value(data, "email"), so_dien_thoai: value(data, "so_dien_thoai"),
          vai_tro: value(data, "vai_tro"),
        };
        if (updating) payload.trang_thai = value(data, "trang_thai");
        if (data.get("mat_khau")) {
          payload.mat_khau = String(data.get("mat_khau"));
          payload.xac_nhan_mat_khau = String(data.get("xac_nhan_mat_khau"));
        }
        if (updating) await patch("management/accounts/" + id, payload);
        else await post("management/accounts", payload);
        refresh("Đã cập nhật tài khoản.");
      });
    });
    listen("[data-disable]", button => confirm("Vô hiệu tài khoản?", "Người dùng sẽ không thể đăng nhập khi tài khoản bị vô hiệu.", async () => {
      await remove("management/accounts/" + button.dataset.disable);
      refresh("Đã vô hiệu tài khoản.");
    }, "Vô hiệu tài khoản"));
  });
}

export async function promotionsAdmin() {
  const search = params();
  const states = ["NHAP", "KICH_HOAT", "TAM_DUNG", "KET_THUC"];
  const formats = [["PHAN_TRAM", "Phần trăm"], ["SO_TIEN", "Số tiền"]];
  const page = await get("management/promotions", search);
  return mount(heading("Khuyến mãi", "Gán chương trình cho SKU trong mục Sản phẩm.", titleTools("Thêm chương trình")) +
    filter(search, choice("Trạng thái", "trang_thai", options(states, "Tất cả trạng thái"), search.trang_thai), "Tên chương trình hoặc mã") +
    table(["Chương trình", "Mức giảm", "Thời gian", "Lượt đã dùng", "Trạng thái", ""], page.items.map(item => [
      "<b>" + esc(item.ten_chuong_trinh) + "</b><br><small>" + esc(item.ma_giam_gia || "Áp dụng tự động") + "</small>",
      item.hinh_thuc === "PHAN_TRAM" ? Number(item.gia_tri_giam) + "%" : money(item.gia_tri_giam),
      time(item.bat_dau_luc) + "<br>" + time(item.ket_thuc_luc), item.so_luot_da_dung + " / " + (item.gioi_han_luot_dung ?? "∞"),
      badge(item.trang_thai), '<div class="actions">' + editButton(item.khuyen_mai_id) +
      (item.trang_thai === "NHAP" ? action("Xóa", 'data-delete="' + item.khuyen_mai_id + '"', "text-btn danger-text") : "") + "</div>",
    ])) + pager(page), () => {
    listen("[data-edit]", async button => {
      const id = button.dataset.edit;
      const updating = id !== "new";
      const item = updating ? await get("management/promotions/" + id) : {};
      const possiblyActive = item.trang_thai === "KICH_HOAT";
      formDialog(updating ? "Sửa chương trình" : "Thêm chương trình",
        field("Tên chương trình", "ten_chuong_trinh", item.ten_chuong_trinh, "text", 'required maxlength="200"') +
        '<div class="form-grid">' + field("Mã giảm giá (tùy chọn)", "ma_giam_gia", item.ma_giam_gia, "text", 'maxlength="50"') +
        choice("Trạng thái", "trang_thai", options(states), item.trang_thai || "NHAP") +
        choice("Hình thức", "hinh_thuc", formats, item.hinh_thuc) +
        field("Mức giảm", "gia_tri_giam", item.gia_tri_giam, "number", 'required min="0.01" step="0.01"') +
        field("Bắt đầu (giờ Việt Nam)", "bat_dau_luc", localDateTime(item.bat_dau_luc), "datetime-local", "required") +
        field("Kết thúc (giờ Việt Nam)", "ket_thuc_luc", localDateTime(item.ket_thuc_luc), "datetime-local", "required") +
        field("Đơn tối thiểu (₫)", "gia_tri_don_toi_thieu", item.gia_tri_don_toi_thieu ?? 0, "number", 'required min="0" step="0.01"') +
        field("Mức giảm tối đa (₫)", "muc_giam_toi_da", item.muc_giam_toi_da, "number", 'min="0.01" step="0.01"') +
        field("Giới hạn lượt", "gioi_han_luot_dung", item.gioi_han_luot_dung, "number", 'min="1" max="2147483647"') +
        "</div>" + (possiblyActive ? check("Xác nhận sửa chương trình đã kích hoạt", "xac_nhan_sua") : ""),
      async data => {
        const payload = {
          ten_chuong_trinh: value(data, "ten_chuong_trinh"), ma_giam_gia: value(data, "ma_giam_gia") || null,
          trang_thai: value(data, "trang_thai"), hinh_thuc: value(data, "hinh_thuc"), gia_tri_giam: value(data, "gia_tri_giam"),
          bat_dau_luc: value(data, "bat_dau_luc") + ":00+07:00", ket_thuc_luc: value(data, "ket_thuc_luc") + ":00+07:00",
          gia_tri_don_toi_thieu: value(data, "gia_tri_don_toi_thieu"), muc_giam_toi_da: value(data, "muc_giam_toi_da") || null,
          gioi_han_luot_dung: Number(data.get("gioi_han_luot_dung")) || null, xac_nhan_sua: data.has("xac_nhan_sua"),
        };
        if (updating) await patch("management/promotions/" + id, payload);
        else await post("management/promotions", payload);
        refresh("Đã lưu chương trình.");
      });
    });
    listen("[data-delete]", button => confirm("Xóa chương trình nháp?", "Backend sẽ kiểm tra chương trình chưa có SKU và lượt sử dụng.", async () => {
      await remove("management/promotions/" + button.dataset.delete);
      refresh("Đã xóa chương trình.");
    }, "Xóa chương trình"));
  });
}

