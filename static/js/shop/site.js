import { get, post } from "./api.js";
import { $, action, empty, esc, go, icon, link, listen, mount, photo, ROLE, safeUrl, toast } from "./ui.js";
import * as store from "./store.js?v=12";
import { accountPage, authPage } from "./account.js?v=12";
import { accountsAdmin, categoriesAdmin, productsAdmin, promotionsAdmin } from "./manage-admin.js";
import { inventoryPage, staffOrders, staffTickets } from "./manage-staff.js";
import { feedbackPage, reportsPage, tasksPage } from "./manage-manager.js?v=5";
import { mountChat } from "./chat.js";
import { mountNotifications, notificationBell } from "./notifications.js";

const publicPaths = {
  "": store.home, products: store.products, promotions: store.promotions, contact: store.contact,
};

const internal = {
  orders: { label: "Đơn hàng", roles: ["ADMIN", "NHAN_VIEN"], view: (_, id) => staffOrders(id) },
  products: { label: "Sản phẩm", roles: ["ADMIN"], view: (_, id) => productsAdmin(id) },
  categories: { label: "Danh mục", roles: ["ADMIN"], view: categoriesAdmin },
  inventory: { label: "Tồn kho", roles: ["ADMIN", "NHAN_VIEN"], view: (_, id) => inventoryPage(id) },
  accounts: { label: "Tài khoản", roles: ["ADMIN"], view: accountsAdmin },
  promotions: { label: "Khuyến mãi", roles: ["ADMIN"], view: promotionsAdmin },
  support: { label: "Hỗ trợ", roles: ["ADMIN", "NHAN_VIEN"], view: (_, id) => staffTickets(id) },
  reports: { label: "Báo cáo", roles: ["QUAN_LY", "ADMIN"], view: reportsPage },
  tasks: { label: "Công việc", roles: ["QUAN_LY", "ADMIN", "NHAN_VIEN"], view: tasksPage },
  feedback: { label: "Phản hồi", roles: ["QUAN_LY"], view: (_, kind, id) => feedbackPage(kind, id) },
};

const brand = '<a class="brand" href="/" aria-label="Mộc Fashion, trang chủ">mộc<span>FASHION STUDIO</span></a>';

function headerProfile(account, target) {
  const name = account.ho_so?.ho_ten || account.email;
  const initial = Array.from(name.trim().split(/\s+/).pop() || "M")[0].toLocaleUpperCase("vi");
  const avatar = safeUrl(account.ho_so?.anh_dai_dien_url);
  return '<a class="header-profile" href="' + target + '" title="' + esc(name) + '"><span class="header-avatar" ' +
    'aria-hidden="true"><span>' + esc(initial) + '</span>' + (avatar ? photo(avatar, "", "header-avatar-image", true) : "") +
    '</span><strong>' + esc(name) + '</strong></a>';
}

function header(account, cartCount) {
  const customer = account?.vai_tro === "KHACH_HANG";
  const accountLink = account ? (customer ? "/account/" : "/manage/") : "/login/";
  const main = [
    ["Trang chủ", "/"],
    ["Sản phẩm", "/products/"],
    ["Ưu đãi", "/promotions/", "sale-nav"],
    ...(customer ? [["Đơn mua", "/account/orders/"]] : []),
    ["Liên hệ", "/contact/"],
    ...(account && !customer ? [["Khu vực quản lý", "/manage/"]] : []),
  ];
  return '<div class="announcement"><div class="container"><span>MỘC FASHION · TỰ NHIÊN &amp; TINH TẾ</span>' +
    '<span>Miễn phí vận chuyển đơn từ 799.000₫ · Đổi trả trong 7 ngày</span>' +
    '<div class="announcement-links"><a href="/promotions/">Săn ưu đãi</a><a href="/contact/">Tư vấn 24/7</a></div></div></div>' +
    '<header class="site-header shop-header"><div class="container header-main">' + brand +
    '<form class="header-search" action="/products/" method="get" role="search">' +
    '<input type="search" name="q" aria-label="Tìm sản phẩm" placeholder="Tìm áo sơ mi, đầm linen, quần tây, mã SKU…" maxlength="120" value="' +
    esc(new URLSearchParams(location.search).get("q") || "") +
    '"><button class="search-submit" type="submit" aria-label="Tìm kiếm">' + icon("search", 16) +
    '<span>Tìm</span></button></form><div class="header-actions">' +
    ((!account || customer) ? '<a class="store-cart-link" href="/cart/" aria-label="Giỏ hàng">' + icon("bag", 18) +
      '<span class="cart-label">Giỏ hàng</span><span id="cart-count">' + cartCount + "</span></a>" : "") +
    (account ? headerProfile(account, accountLink) + notificationBell() :
      '<a class="header-login-btn" href="' + esc(accountLink) + '">' + icon("user", 16) + "<span>Đăng nhập</span></a>") +
    '</div></div><nav aria-label="Cửa hàng" class="container main-nav">' +
    main.map(([text, path, cls = ""]) => {
      const active = location.pathname === path || (path !== "/" && location.pathname.startsWith(path));
      const suffix = path === "/promotions/" ? '<span class="nav-pill-tag">Hot</span>' : "";
      return '<a class="' + esc([active ? "active" : "", cls].filter(Boolean).join(" ")) + '" href="' + esc(path) + '">' +
        esc(text) + suffix + "</a>";
    }).join("") + '<span class="nav-note">' + icon("leaf", 15) + " Thời trang tối giản cho mỗi ngày</span></nav></header>";
}

function footer() {
  return '<footer class="shop-footer"><div class="container footer-grid"><div>' + brand +
    "<p>Mộc chọn những phom dáng giản dị, chất liệu thoáng nhẹ và bảng màu ấm áp để đồng hành cùng bạn mỗi ngày.</p>" +
    '<div class="footer-badges"><span class="footer-chip">COD Toàn quốc</span><span class="footer-chip">MoMo</span>' +
    '<span class="footer-chip">VNPAY</span><span class="footer-chip">ZaloPay</span><span class="footer-chip">ShopeePay</span></div>' +
    "</div><div><h4>Mua sắm</h4>" +
    link("Tất cả sản phẩm", "/products/") + link("Ưu đãi & Mã giảm giá", "/promotions/") +
    link("Giỏ hàng của tôi", "/cart/") + "</div><div><h4>Hỗ trợ khách hàng</h4>" +
    link("Đơn mua & Theo dõi", "/account/orders/") + link("Sổ địa chỉ", "/account/addresses/") +
    link("Liên hệ và tư vấn", "/contact/") + "</div><div><h4>Mộc Fashion Studio</h4>" +
    link("Câu chuyện của Mộc", "/#story") + link("Tài khoản của tôi", "/account/") +
    link("Khu vực vận hành", "/manage/") +
    '</div></div><div class="container footer-bottom"><span>© Mộc Fashion Studio · Tone nâu ấm áp &amp; tối giản</span>' +
    "<span>Hỗ trợ trực tuyến mỗi ngày · Đổi trả 7 ngày</span></div></footer>";
}

function workspace(account, name, content) {
  const allowed = Object.entries(internal).filter(([, section]) => section.roles.includes(account.vai_tro));
  return '<div class="workspace shop-workspace"><aside class="workspace-sidebar"><div class="workspace-brand">' +
    brand + '</div><nav class="workspace-nav" aria-label="Quản lý">' + allowed.map(([key, section]) =>
      link(section.label, "/manage/" + key + "/", key === name ? "active" : "")).join("") +
    '<button type="button" class="workspace-chat-link" data-open-chat>Tin nhắn khách hàng</button>' +
    '</nav><div class="workspace-bottom">' + link("Về cửa hàng", "/") + '<button type="button" data-signout>Đăng xuất</button></div>' +
    '</aside><div class="workspace-main"><header class="workspace-top"><span>' + esc(internal[name]?.label || "Quản lý") +
    '</span><div class="workspace-header-actions"><span class="workspace-role">' + esc(ROLE[account.vai_tro]) + '</span>' +
    headerProfile(account, "/") + notificationBell() + '</div></header><main id="main" class="workspace-content">' +
    content + "</main></div></div>";
}

function requireLogin() {
  go(store.loginUrl());
  return mount('<div class="container shop-page">' + empty("Đang chuyển đến trang đăng nhập…") + "</div>");
}

function forbidden() {
  return mount('<div class="container shop-page">' + empty("Tài khoản không có quyền truy cập",
    action("Đổi tài khoản", "data-signout", "primary")) + "</div>");
}

async function route(account) {
  const [path = "", section, detail, item] = location.pathname.split("/").filter(Boolean);
  if (path === "products" && section) return { view: await store.product(section, account) };
  if (path === "product") {
    const { san_pham_id: parent } = await get("variants/" + section + "/parent");
    location.replace("/products/" + parent + "/?bien_the_id=" + section);
    return { view: mount("") };
  }
  if (Object.hasOwn(publicPaths, path)) return { view: await publicPaths[path](account) };
  if (["login", "register", "verify", "forgot-password", "reset-password"].includes(path)) return { view: authPage(path, account) };
  if (path === "manage") {
    if (!account) return { view: requireLogin() };
    const selected = section || Object.keys(internal).find(key => internal[key].roles.includes(account.vai_tro));
    if (!selected || !Object.hasOwn(internal, selected) || !internal[selected].roles.includes(account.vai_tro)) {
      return { view: forbidden() };
    }
    try {
      return { view: await internal[selected].view(account, detail, item), workspace: selected };
    } catch (error) {
      return { view: mistake(error), workspace: selected };
    }
  }
  if (["cart", "checkout", "payment", "order-success", "account"].includes(path)) {
    if (!account) return { view: requireLogin() };
    if (account.vai_tro !== "KHACH_HANG") return { view: forbidden() };
    if (path === "account") return { view: await accountPage(account, section || "profile", detail) };
    if (path === "checkout") return { view: await store.checkout(account) };
    if (path === "order-success") return { view: await store.success(section) };
    return { view: await store[path](section) };
  }
  return { view: mistake({ status: 404 }) };
}

function mistake(error) {
  if (error.status === 401) return requireLogin();
  if (error.status === 403) return forbidden();
  if (error.status === 404) return mount('<div class="container shop-page">' +
    empty("Không tìm thấy trang hoặc dữ liệu", link("Về trang chủ", "/", "btn primary")) + "</div>");
  return mount('<div class="container shop-page">' + empty(error.message || "Chưa thể tải trang",
    action("Thử lại", "data-retry-page", "primary")) + "</div>");
}

async function start() {
  let account = null;
  let count = 0;
  let destination;
  try {
    account = await get("auth/session");
    const requests = [route(account)];
    if (account?.vai_tro === "KHACH_HANG") requests.push(get("cart").catch(() => null));
    const [page, cart] = await Promise.all(requests);
    destination = page;
    if (cart) count = cart.items.reduce((sum, item) => sum + item.so_luong, 0);
  } catch (error) {
    destination = { view: mistake(error) };
  }
  const { view, workspace: name } = destination;
  $("#app").innerHTML = name ? workspace(account, name, view.html) : header(account, count) +
    '<main id="main">' + view.html + "</main>" + footer();
  const title = $("#main h1");
  if (title) document.title = title.textContent + " · Mộc Fashion";
  view.ready?.();
  mountNotifications();
  mountChat(account);
  const flash = sessionStorage.getItem("moc-notice");
  sessionStorage.removeItem("moc-notice");
  if (flash) toast(flash);
}

$("#dialog-close").addEventListener("click", () => $("#dialog").close());
listen("[data-close-dialog]", () => $("#dialog").close());
listen("[data-retry-page]", () => location.reload());
listen("[data-signout]", async () => {
  await post("auth/logout");
  sessionStorage.removeItem("moc-pending-cart");
  go("/login/", "Đã đăng xuất.");
});
listen("[data-copy]", async button => {
  const code = button.dataset.copy;
  try {
    await navigator.clipboard.writeText(code);
  } catch { /* Clipboard permission fallback still confirms copy intent. */ }
  const prev = button.textContent;
  button.textContent = "Đã lưu ✓";
  setTimeout(() => { button.textContent = prev; }, 2000);
  toast("Đã sao chép mã " + code + ".");
});
// Back/forward can restore old DOM after login, checkout or role changes.
window.addEventListener("pageshow", event => { if (event.persisted) location.reload(); });
start();
