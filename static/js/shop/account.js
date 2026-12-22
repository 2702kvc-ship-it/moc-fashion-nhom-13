import { get, patch, post, put, queryString, remove, uploadImage } from "./api.js";
import {
  $, action, area, badge, bindForm, check, choice, confirm, dialog, empty, errorBox, esc, field, go, heading,
  icon, imageInput, label, link, listen, mount, options, ORDER_STATES, pager, params, photo, primary, refresh, table,
  time, toast, value,
} from "./ui.js";
import { addressFields, addressPayload, profileContact } from "./store.js?v=12";
import { customerOrder } from "./orders.js?v=10";
import { customerTickets } from "./support.js";

const auth = {
  login: ["Đăng nhập", "Mua sắm và theo dõi đơn hàng của bạn."],
  register: ["Tạo tài khoản", "Tham gia Mộc để lưu địa chỉ và theo dõi đơn mua."],
  verify: ["Xác thực email", "Nhập mã sáu chữ số đã gửi tới email của bạn."],
  "forgot-password": ["Quên mật khẩu", "Nhập email tài khoản để yêu cầu mã đặt lại mật khẩu."],
  "reset-password": ["Đặt lại mật khẩu", "Nhập mã xác thực và mật khẩu mới."],
};

const nextUrl = () => {
  const next = params().next;
  if (next?.startsWith("/") && !next.startsWith("//") && !next.includes("\\") &&
      new URL(next, location.origin).origin === location.origin) return next;
  return null;
};

const credentials = data => ({
  mat_khau: String(data.get("mat_khau") || ""),
  xac_nhan_mat_khau: String(data.get("xac_nhan_mat_khau") || ""),
});

const passwordFields = (labelText = "Mật khẩu") => field(labelText, "mat_khau", "", "password",
  'required minlength="8" maxlength="128" autocomplete="new-password"') +
  field("Xác nhận mật khẩu", "xac_nhan_mat_khau", "", "password", 'required minlength="8" maxlength="128" autocomplete="new-password"');

function otpUrl(page, email, next) {
  sessionStorage.setItem("moc-otp-email", email);
  return "/" + page + "/" + queryString({ next });
}

export function authPage(page, account) {
  const [title, description] = auth[page];
  const rememberedEmail = sessionStorage.getItem("moc-otp-email") || "";
  if (page === "login" && account) {
    return mount('<div class="container shop-page">' +
      empty("Bạn đã đăng nhập", link("Tiếp tục", account.vai_tro === "KHACH_HANG" ? "/account/" : "/manage/", "btn primary") +
        " " + action("Đổi tài khoản", "data-signout")) + "</div>");
  }
  const optionalNext = queryString({ next: nextUrl() });
  const loginLink = link("Đăng nhập", "/login/" + optionalNext, "text-link");
  const emailField = field("Email", "email", rememberedEmail, "email", 'required maxlength="254" autocomplete="email"');
  const otpField = field("Mã xác thực", "otp", "", "text",
    'required inputmode="numeric" pattern="[0-9]{6}" maxlength="6" autocomplete="one-time-code"');
  const fields = {
    login: field("Email hoặc số điện thoại", "dinh_danh", "", "text", 'required maxlength="254" autocomplete="username"') +
      field("Mật khẩu", "mat_khau", "", "password", 'required maxlength="128" autocomplete="current-password"') +
      '<div class="form-between">' + link("Quên mật khẩu?", "/forgot-password/" + optionalNext, "text-link") + "</div>",
    register: field("Họ và tên", "ho_ten", "", "text", 'required maxlength="150" autocomplete="name"') + emailField +
      field("Số điện thoại", "so_dien_thoai", "", "tel", 'required maxlength="20" autocomplete="tel"') + passwordFields(),
    verify: emailField + otpField,
    "forgot-password": emailField,
    "reset-password": emailField + otpField + passwordFields("Mật khẩu mới"),
  };
  return mount('<div class="container"><div class="auth-layout"><div class="auth-visual">' +
    photo("/static/img/story.jpg", "", "", true) +
    '<div><span class="eyebrow">MỘC FASHION STUDIO</span><h2>Đơn giản.<br>Tự nhiên.<br><em>Là chính bạn.</em></h2>' +
    "<p style=\"color:#f7ebe0;margin:0;font-size:13px\">Đồng bộ giỏ hàng, lưu địa chỉ và theo dõi đơn mua mọi lúc.</p></div></div>" +
    '<section class="auth-content"><span class="eyebrow">TÀI KHOẢN MỘC</span><h1>' + esc(title) + "</h1><p>" + esc(description) +
    '</p><form id="auth-form">' + fields[page] + errorBox +
    '<button type="submit" class="btn primary full">' + esc(page === "forgot-password" ? "Gửi mã xác thực" : title) + "</button></form>" +
    (page === "verify" || page === "reset-password" ? "<p>" + action("Gửi lại mã", "data-resend-otp", "text-btn") + "</p>" : "") +
    '<div class="auth-other">' + (page === "login" ?
      "Chưa có tài khoản? " + link("Đăng ký ngay", "/register/" + optionalNext, "text-link") : loginLink) +
    "</div></section></div></div>", () => {
    const purpose = page === "verify" ? "DANG_KY" : "DAT_LAI_MAT_KHAU";
    bindForm("#auth-form", async data => {
      const email = value(data, "email");
      const next = nextUrl();
      if (page === "login") {
        let result;
        try {
          result = await post("auth/login", { dinh_danh: value(data, "dinh_danh"),
            mat_khau: String(data.get("mat_khau") || "") });
        } catch (error) {
          if (error.code !== "verification_required" || !error.details?.email) throw error;
          go(otpUrl("verify", error.details.email, next), "Nhập mã đã nhận hoặc bấm Gửi lại mã.");
          return;
        }
        let message = "Đã đăng nhập.";
        const pending = sessionStorage.getItem("moc-pending-cart");
        sessionStorage.removeItem("moc-pending-cart");
        const customer = result.account.vai_tro === "KHACH_HANG";
        if (pending && customer) {
          try {
            const line = JSON.parse(pending);
            await post("cart", {
              bien_the_san_pham_id: line.bien_the_san_pham_id ?? line.san_pham_id,
              so_luong: line.so_luong,
            });
            message = "Đã đăng nhập và thêm sản phẩm vào giỏ.";
          } catch (error) {
            message = "Đã đăng nhập. " + error.message;
          }
        }
        go((customer && next) || result.redirect, message);
      } else if (page === "register") {
        const result = await post("auth/register", { ho_ten: value(data, "ho_ten"), email,
          so_dien_thoai: value(data, "so_dien_thoai"), ...credentials(data) });
        go(otpUrl("verify", email, next), result.otp_da_gui ? "Đã gửi mã xác thực." : "Chưa gửi được mã. Thử gửi lại sau ít phút.");
      } else if (page === "forgot-password") {
        await post("auth/otp", { email, muc_dich: purpose });
        go(otpUrl("reset-password", email, next), "Nếu tài khoản tồn tại, mã xác thực sẽ được gửi qua email.");
      } else {
        await post("auth/verify", { email, muc_dich: purpose, otp: value(data, "otp"),
          ...(page === "reset-password" ? credentials(data) : {}) });
        sessionStorage.removeItem("moc-otp-email");
        go("/login/" + optionalNext, page === "verify" ? "Đã xác thực email. Bạn có thể đăng nhập." : "Đã đặt lại mật khẩu.");
      }
    });
    listen("[data-resend-otp]", async () => {
      const input = $("#auth-form").elements.email;
      if (!input.reportValidity()) return;
      await post("auth/otp", { email: input.value.trim(), muc_dich: purpose });
      toast("Đã tiếp nhận yêu cầu gửi lại mã.");
    });
  });
}

const navigation = [
  ["Hồ sơ cá nhân", "/account/", "user"],
  ["Đơn mua", "/account/orders/", "bag"],
  ["Sổ địa chỉ", "/account/addresses/", "box"],
  ["Đổi mật khẩu", "/account/security/", "shield"],
  ["Hỗ trợ", "/account/support/", "chat"],
];

function sideNav(account) {
  const profile = account.ho_so;
  return '<aside class="account-sidebar panel"><div class="account-identity">' +
    (profile?.anh_dai_dien_url ? photo(profile.anh_dai_dien_url, "Ảnh đại diện", "account-profile-thumb") : "") +
    '<div><strong>' + esc(profile?.ho_ten || account.email) + "</strong>" +
    (profile?.ho_ten ? '<small class="account-email">' + esc(account.email) + "</small>" : "") +
    '</div></div><nav aria-label="Tài khoản">' + navigation.map(([text, target, iconName]) => {
      const current = location.pathname === target;
      const active = current || (target !== "/account/" && location.pathname.startsWith(target));
      const currentAttrs = active ? ' class="active" aria-current="' + (current ? "page" : "location") + '"' : "";
      return '<a href="' + esc(target) + '"' + currentAttrs + ">" +
        icon(iconName, 16) + "<span>" + esc(text) + "</span></a>";
    }).join("") + '<button type="button" data-signout>Đăng xuất</button></nav></aside>';
}

async function profileView() {
  const { account, ho_so: profile } = await get("me");
  return mount(heading("Hồ sơ cá nhân", "Quản lý thông tin liên hệ và ảnh đại diện của bạn.") + '<form class="panel" id="profile-form">' +
    '<div class="profile-picture">' + photo(profile?.anh_dai_dien_url, "Ảnh đại diện") + "</div>" +
    field("Họ và tên", "ho_ten", profile?.ho_ten, "text", 'required maxlength="150"') +
    '<div class="form-grid">' + field("Email", "email", account.email, "email", 'required maxlength="254"') +
    field("Số điện thoại", "so_dien_thoai", account.so_dien_thoai, "tel", 'required maxlength="20"') + "</div>" +
    '<div id="profile-confirm" hidden>' + field("Mật khẩu hiện tại để xác nhận thông tin liên hệ", "mat_khau_hien_tai", "",
      "password", 'autocomplete="current-password"') + "</div>" +
    field("Ngày sinh", "ngay_sinh", profile?.ngay_sinh, "date") +
    field("Địa chỉ cá nhân", "dia_chi", profile?.dia_chi, "text", 'maxlength="500"') +
    field("URL ảnh đại diện", "anh_dai_dien_url", profile?.anh_dai_dien_url, "text", 'maxlength="1000"') +
    imageInput("Hoặc tải ảnh mới", "avatar") + errorBox + primary("Lưu hồ sơ") + "</form>", () => {
    const form = $("#profile-form");
    const notice = $("#profile-confirm");
    const changed = () => form.elements.email.value.trim() !== account.email ||
      form.elements.so_dien_thoai.value.trim() !== account.so_dien_thoai;
    form.addEventListener("input", () => {
      notice.hidden = !changed();
      form.elements.mat_khau_hien_tai.required = changed();
    });
    bindForm(form, async data => {
      const fields = {
        ho_ten: value(data, "ho_ten"), ngay_sinh: value(data, "ngay_sinh") || null,
        dia_chi: value(data, "dia_chi") || null,
        anh_dai_dien_url: await uploadImage(data.get("avatar")) || value(data, "anh_dai_dien_url") || null,
      };
      const email = value(data, "email");
      const phone = value(data, "so_dien_thoai");
      if (email !== account.email) fields.email = email;
      if (phone !== account.so_dien_thoai) fields.so_dien_thoai = phone;
      if (fields.email || fields.so_dien_thoai) fields.mat_khau_hien_tai = String(data.get("mat_khau_hien_tai") || "");
      const result = await patch("me", fields);
      if (result.can_xac_thuc_email) go(otpUrl("verify", email), result.otp_da_gui ?
        "Xác thực email mới để tiếp tục." : "Chưa gửi được mã. Vui lòng thử gửi lại.");
      else refresh("Đã lưu hồ sơ.");
    });
  });
}

function passwordView() {
  return mount(heading("Đổi mật khẩu", "Bảo vệ tài khoản bằng mật khẩu mạnh và riêng tư.") + '<form class="panel" id="password-form">' +
    field("Mật khẩu hiện tại", "mat_khau_hien_tai", "", "password", 'required autocomplete="current-password"') +
    passwordFields("Mật khẩu mới") + errorBox + primary("Đổi mật khẩu") + "</form>", () =>
    bindForm("#password-form", async data => {
      await post("me/password", { mat_khau_hien_tai: String(data.get("mat_khau_hien_tai") || ""), ...credentials(data) });
      refresh("Đã đổi mật khẩu.");
    }));
}

function addressDialog(item) {
  dialog(item.thong_tin_ca_nhan_id ? "Sửa địa chỉ" : "Thêm địa chỉ giao hàng",
    '<form id="address-form">' + addressFields(item) + check("Đặt làm mặc định", "la_mac_dinh", item.la_mac_dinh) +
    errorBox + '<div class="actions end">' + primary("Lưu địa chỉ") + "</div></form>", () =>
    bindForm("#address-form", async data => {
      const payload = { ...addressPayload(data), la_mac_dinh: data.has("la_mac_dinh") };
      if (item.thong_tin_ca_nhan_id) await put("me/addresses/" + item.thong_tin_ca_nhan_id, payload);
      else await post("me/addresses", payload);
      refresh("Đã lưu địa chỉ.");
    })
  );
}

async function addressesView(account) {
  const items = await get("me/addresses");
  return mount(heading("Sổ địa chỉ", "Lưu địa chỉ nhận hàng để đặt đơn nhanh hơn.", action("Thêm địa chỉ", 'data-address="new"', "primary")) +
    (items.length ? '<div class="address-grid">' + items.map(item => {
      const id = item.thong_tin_ca_nhan_id;
      return '<article class="panel"><div class="row-between"><h3>' + esc(item.ho_ten) + "</h3>" +
        (item.la_mac_dinh ? badge("HOAT_DONG", "Mặc định") : "") + "</div><p>" + esc(item.dia_chi) +
        "<br>" + esc(item.so_dien_thoai_lien_he) + '</p><div class="actions">' +
        action("Sửa", 'data-address="' + id + '"', "text-btn") +
        (!item.la_mac_dinh ? action("Đặt mặc định", 'data-default-address="' + id + '"', "text-btn") : "") +
        action("Xóa", 'data-remove-address="' + id + '"', "text-btn danger-text") + "</div></article>";
    }).join("") + "</div>" : empty("Bạn chưa lưu địa chỉ nào")), () => {
    listen("[data-address]", button => addressDialog(items.find(item =>
      item.thong_tin_ca_nhan_id === Number(button.dataset.address)) || profileContact(account)));
    listen("[data-default-address]", async button => {
      await post("me/addresses/" + button.dataset.defaultAddress + "/default");
      refresh("Đã đặt địa chỉ mặc định.");
    });
    listen("[data-remove-address]", button => confirm("Xóa địa chỉ?", "Địa chỉ trên các đơn đã đặt vẫn được lưu.", async () => {
      await remove("me/addresses/" + button.dataset.removeAddress);
      refresh("Đã xóa địa chỉ.");
    }, "Xóa địa chỉ"));
  });
}

async function ordersView() {
  const search = params();
  const page = await get("orders", search);
  const statusTabs = [["", "Tất cả"], ...ORDER_STATES.map(key => [key, label(key)])];
  const totalOrders = Object.values(page.theo_trang_thai || {}).reduce((sum, count) => sum + Number(count || 0), 0);
  return mount(heading("Đơn mua", "Xem lịch sử mua hàng và tiến độ giao nhận.") +
    '<nav class="order-status-tabs" aria-label="Lọc trạng thái đơn">' +
    statusTabs.map(([key, text]) => {
      const count = key ? (page.theo_trang_thai?.[key] || 0) : totalOrders;
      const active = (search.trang_thai || "") === key;
      return '<a class="' + (active ? "active" : "") + '" href="/account/orders/' +
        queryString({ q: search.q, trang_thai: key }) + '">' + esc(text) + " (" + count + ")</a>";
    }).join("") + "</nav>" +
    '<form class="panel shop-filterbar" method="get">' +
    field("Tìm theo mã đơn hoặc sản phẩm", "q", search.q, "search") +
    choice("Trạng thái", "trang_thai", options(ORDER_STATES, "Tất cả trạng thái").map(([key, text]) =>
      [key, key ? text + " (" + (page.theo_trang_thai[key] || 0) + ")" : text]), search.trang_thai) + primary("Lọc") + "</form>" +
    table(["Mã đơn", "Ngày đặt", "Thanh toán", "Trạng thái", ""], page.items.map(order => [
      "<strong>" + esc(order.ma_don_hang) + "</strong>", time(order.dat_luc), esc(label(order.kenh_thanh_toan)),
      badge(order.trang_thai_don_hang_id),
      link("Chi tiết →", "/account/orders/" + order.don_hang_id + "/", "text-link"),
    ]), "Bạn chưa có đơn phù hợp") + pager(page));
}

export async function accountPage(account, section, id) {
  const views = {
    profile: profileView, addresses: () => addressesView(account), security: passwordView,
    orders: () => id ? customerOrder(id) : ordersView(),
    support: () => customerTickets(id),
  };
  const view = await views[section]();
  return mount('<div class="container shop-page account-layout">' + sideNav(account) + "<div>" +
    view.html + "</div></div>", view.ready);
}
