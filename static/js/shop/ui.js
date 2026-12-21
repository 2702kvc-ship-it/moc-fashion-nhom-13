import { queryString } from "./api.js";

export const $ = (selector, root = document) => root.querySelector(selector);
export const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
export const esc = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
}[char]));
export const params = () => Object.fromEntries(new URLSearchParams(location.search));
export const money = value => new Intl.NumberFormat("vi-VN", { style: "currency", currency: "VND" }).format(Number(value || 0));
export const time = value => value ? new Date(value).toLocaleString("vi-VN", {
  timeZone: "Asia/Ho_Chi_Minh", dateStyle: "short", timeStyle: "short",
}) : "—";
export const localDay = (source = new Date()) => new Intl.DateTimeFormat("en-CA", {
  timeZone: "Asia/Ho_Chi_Minh", year: "numeric", month: "2-digit", day: "2-digit",
}).format(source);

export function localDateTime(value) {
  if (!value) return "";
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Ho_Chi_Minh", year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  }).formatToParts(new Date(value)).map(part => [part.type, part.value]));
  return parts.year + "-" + parts.month + "-" + parts.day + "T" + parts.hour + ":" + parts.minute;
}

export function safeUrl(value, fallback = "") {
  if (!value) return fallback;
  try {
    const url = new URL(value, location.origin);
    if (["https:", "http:"].includes(url.protocol)) return url.href;
  } catch { /* An invalid URL leaves a placeholder. */ }
  return fallback;
}

const iconPaths = {
  search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 4.5 4.5"/>',
  bag: '<path d="M5 8h14l1 12H4L5 8Z"/><path d="M8.5 8V6a3.5 3.5 0 0 1 7 0v2"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 20v-1.5a7.5 7.5 0 0 1 16 0V20"/>',
  truck: '<path d="M1 5h13v11H1zM14 9h4l4 4v3h-8"/><circle cx="5.5" cy="17.5" r="2.5"/><circle cx="18.5" cy="17.5" r="2.5"/>',
  refresh: '<path d="M20 7v5h-5M4 17v-5h5"/><path d="M6.5 7a7.5 7.5 0 0 1 12.5 2M5 15a7.5 7.5 0 0 0 12.5 2"/>',
  leaf: '<path d="M20 4C9 2 2 9 6 17s17 3 14-13ZM5 19 15 9"/>',
  shield: '<path d="m12 2 8 3.5v6c0 5.5-8 8.5-8 8.5s-8-3-8-8.5v-6L12 2Z"/><path d="m8.5 11.5 2.5 2.5 4.5-5"/>',
  chat: '<path d="M21 11.5a8.5 8.5 0 0 1-8.5 8.5H4l2-4.5A8.5 8.5 0 1 1 21 11.5Z"/><path d="M8.5 10.5h7m-7 3.5h4.5"/>',
  ticket: '<path d="M3 5h18v4.5a2.5 2.5 0 0 0 0 5V19H3v-4.5a2.5 2.5 0 0 0 0-5V5Z"/><path d="M14 5v3m0 3v3m0 3v2"/>',
  arrow: '<path d="M5 12h14m-5-5 5 5-5 5"/>',
  check: '<path d="m5 12.5 4.5 4.5L19 7"/>',
  filter: '<path d="M3 6h18M6 12h12M10 18h4"/>',
  tag: '<path d="M12 3H5a2 2 0 0 0-2 2v7l9 9 9-9-9-9Z"/><circle cx="7.5" cy="7.5" r="1.2"/>',
  star: '<path d="m12 2.5 2.9 5.9 6.5.9-4.7 4.6 1.1 6.5L12 17.3l-5.8 3.1 1.1-6.5-4.7-4.6 6.5-.9L12 2.5Z"/>',
  eye: '<path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6Z"/><circle cx="12" cy="12" r="2.5"/>',
  eyeOff: '<path d="M3 3l18 18M10.6 10.6a2.5 2.5 0 0 0 3.3 3.3"/><path d="M6.4 6.4C4.2 8 2.5 10.5 2 12c1.4 3.4 5.2 6 10 6 1.7 0 3.3-.4 4.7-1M9.9 4.3A10.7 10.7 0 0 1 12 4c4.8 0 8.6 2.6 10 6-.5 1.2-1.4 2.6-2.7 3.8"/>',
  sliders: '<path d="M4 7h16M4 17h16"/><circle cx="8" cy="7" r="2" fill="currentColor"/><circle cx="16" cy="17" r="2" fill="currentColor"/>',
  sparkles: '<path d="m12 3 1.7 4.8L18.5 9.5l-4.8 1.7L12 16l-1.7-4.8L5.5 9.5l4.8-1.7L12 3Z"/><path d="m19 16 .8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16Z"/>',
  box: '<path d="m12 3 8.5 4.5v9L12 21l-8.5-4.5v-9L12 3Z"/><path d="M3.5 7.5 12 12l8.5-4.5M12 12v9"/>',
};

export function icon(name, size = 18) {
  return '<svg width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
    'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    (iconPaths[name] || iconPaths.sparkles) + "</svg>";
}

const colorPalette = [
  ["trắng ngà", "#f4efe6"], ["trắng", "#ffffff"], ["kem", "#efe2cc"],
  ["be cát", "#cbb79c"], ["be", "#d8c5aa"], ["tự nhiên", "#dfd0bc"],
  ["nâu cacao", "#5a3827"], ["nâu hạt dẻ", "#7f4d32"], ["nâu nhạt", "#b48a6b"], ["nâu", "#764c34"],
  ["cam đất", "#bc6d47"], ["hồng đất", "#ba7d73"], ["hồng phấn", "#e6c3c6"],
  ["đỏ mận", "#7c2e39"], ["đỏ trầm", "#9b313a"], ["đỏ", "#b93d3d"],
  ["xanh denim", "#4e6880"], ["xanh nhạt", "#9bb5c4"], ["xanh olive", "#757c55"],
  ["olive", "#757c55"], ["xanh rêu", "#556448"], ["xanh", "#4d6e8c"],
  ["than chì", "#454341"], ["xám sáng", "#cfd0cd"], ["xám", "#94908b"], ["đen", "#292421"],
];

export function swatchColor(name) {
  const key = String(name || "").trim().toLowerCase();
  const match = colorPalette.find(([label]) => key.includes(label));
  return match ? match[1] : "#c3ae97";
}

export const ROLE = { KHACH_HANG: "Khách hàng", NHAN_VIEN: "Nhân viên", ADMIN: "Quản trị viên", QUAN_LY: "Quản lý" };
export const LABEL = {
  CHO_THANH_TOAN: "Chờ thanh toán", CHO_XAC_NHAN: "Chờ xác nhận", DANG_XU_LY: "Đang xử lý",
  DANG_GIAO: "Đang giao", GIAO_THANH_CONG: "Giao thành công", GIAO_THAT_BAI: "Giao thất bại",
  HOAN_THANH: "Hoàn thành", DA_HUY: "Đã hủy", HET_HAN: "Hết hạn",
  KHOI_TAO: "Khởi tạo", CHO_KET_QUA: "Chờ kết quả", DANG_DOI_SOAT: "Đang đối soát",
  THANH_CONG: "Thành công", THAT_BAI: "Thất bại", CHO_XU_LY: "Chờ xử lý",
  DA_XU_LY: "Đã xử lý", CHUYEN_CAP_TREN: "Chuyển cấp trên", CHAP_NHAN: "Đã chấp nhận",
  TU_CHOI: "Đã từ chối", DANG_BAN: "Đang bán", NGUNG_BAN: "Ngừng bán",
  HOAT_DONG: "Hoạt động", KHOA: "Đã khóa", VO_HIEU: "Vô hiệu", NHAP: "Nháp",
  KICH_HOAT: "Kích hoạt", TAM_DUNG: "Tạm dừng", KET_THUC: "Kết thúc",
  CHUA_THUC_HIEN: "Chưa thực hiện", DANG_THUC_HIEN: "Đang thực hiện",
  COD: "Thanh toán khi nhận hàng", TRUC_TUYEN: "Thanh toán trực tuyến",
  TIEU_CHUAN: "Tiêu chuẩn", NHANH: "Giao nhanh",
  MOMO: "MoMo Sandbox", VNPAY: "VNPAY Sandbox", ZALOPAY: "ZaloPay Sandbox", SHOPEEPAY: "ShopeePay Sandbox",
  DEMO_QR: "QR ngân hàng mô phỏng", DEMO_WALLET: "Ví điện tử mô phỏng",
  DEMO_CARD: "Thẻ mô phỏng", VI_DIEN_TU: "Ví điện tử", THE: "Thẻ",
  TU_VAN: "Tư vấn", KHIEU_NAI: "Khiếu nại", GOP_Y: "Góp ý", HOAN_TIEN: "Hoàn tiền",
  HIEN_THI: "Đang hiển thị", DA_AN: "Đã ẩn", CHO_GUI: "Chờ gửi", DA_GUI: "Đã gửi",
  ...ROLE,
};
export const ORDER_STATES = ["CHO_THANH_TOAN", "CHO_XAC_NHAN", "DANG_XU_LY", "DANG_GIAO", "GIAO_THANH_CONG",
  "GIAO_THAT_BAI", "HOAN_THANH", "DA_HUY", "HET_HAN"];
export const TICKET_STATES = ["CHO_XU_LY", "DANG_XU_LY", "DA_XU_LY", "CHUYEN_CAP_TREN"];
export const TASK_STATES = ["CHUA_THUC_HIEN", "DANG_THUC_HIEN", "HOAN_THANH", "DA_HUY"];
export const label = value => LABEL[value] || value || "—";
export const options = (values, first) => [...(first ? [["", first]] : []), ...values.map(value => [value, label(value)])];

export function badge(value, display = label(value)) {
  const good = ["HOAN_THANH", "HOAT_DONG", "THANH_CONG", "KICH_HOAT", "GIAO_THANH_CONG", "CHAP_NHAN", "DA_XU_LY"];
  const bad = ["DA_HUY", "HET_HAN", "THAT_BAI", "GIAO_THAT_BAI", "VO_HIEU", "KHOA", "TU_CHOI"];
  const color = good.includes(value) ? "success" : bad.includes(value) ? "danger" : "warning";
  return '<span class="badge ' + color + '">' + esc(display) + "</span>";
}

export const primary = (title, attrs = "") => '<button type="submit" class="btn primary" ' + attrs + ">" + esc(title) + "</button>";
export const action = (title, attrs = "", style = "secondary") => '<button type="button" class="btn ' + style + '" ' + attrs + ">" + esc(title) + "</button>";
export const link = (title, href, cls = "") => '<a class="' + esc(cls) + '" href="' + esc(href) + '">' + esc(title) + "</a>";
export const heading = (title, description = "", extra = "") =>
  '<header class="page-heading shop-heading"><div><h1>' + esc(title) + "</h1>" +
  (description ? "<p>" + esc(description) + "</p>" : "") + "</div>" + extra + "</header>";
export const empty = (title, extra = "") => '<div class="empty shop-empty">' + icon("bag", 34) + "<h2>" + esc(title) + "</h2>" + extra + "</div>";
export const errorBox = '<p class="form-error" role="alert" hidden></p>';

export function field(labelText, name, value = "", type = "text", attrs = "") {
  if (type === "password") {
    return '<label class="field"><span>' + esc(labelText) + '</span><div class="password-wrap"><input type="password" name="' +
      esc(name) + '" value="' + esc(value) + '" ' + attrs +
      '><button type="button" class="password-toggle" data-toggle-password aria-label="Hiện mật khẩu">' +
      icon("eye", 17) + "</button></div></label>";
  }
  return '<label class="field"><span>' + esc(labelText) + '</span><input type="' + type + '" name="' + esc(name) +
    '" value="' + esc(value) + '" ' + attrs + "></label>";
}

export function choice(labelText, name, values, selected = "", attrs = "") {
  return '<label class="field"><span>' + esc(labelText) + '</span><select name="' + esc(name) + '" ' + attrs + ">" +
    values.map(([value, text]) => '<option value="' + esc(value) + '"' +
      (String(value) === String(selected ?? "") ? " selected" : "") + ">" + esc(text) + "</option>").join("") + "</select></label>";
}

export const area = (labelText, name, value = "", attrs = "") => '<label class="field"><span>' + esc(labelText) +
  '</span><textarea name="' + esc(name) + '" ' + attrs + ">" + esc(value) + "</textarea></label>";
export const check = (title, name, checked = false) => '<label class="shop-check"><input type="checkbox" name="' +
  esc(name) + '"' + (checked ? " checked" : "") + ">" + esc(title) + "</label>";
export const imageInput = (title, name, multiple = false) => field(title, name, "", "file",
  'accept="image/png,image/jpeg,image/webp"' + (multiple ? " multiple" : ""));

export function photo(source, alt, cls = "", eager = false) {
  const url = safeUrl(source);
  return url ? '<img data-shop-photo referrerpolicy="no-referrer" src="' + esc(url) + '" alt="' + esc(alt) + '" class="' + esc(cls) + '" loading="' +
    (eager ? "eager" : "lazy") + '">' : '<div class="photo-placeholder ' + esc(cls) + '" aria-label="Chưa có ảnh">mộc</div>';
}

document.addEventListener("error", event => {
  const photo = event.target;
  if (!(photo instanceof HTMLImageElement) || !photo.hasAttribute("data-shop-photo")) return;
  const placeholder = document.createElement("div");
  placeholder.className = "photo-placeholder " + photo.className;
  placeholder.setAttribute("role", "img");
  placeholder.setAttribute("aria-label", photo.alt ? "Ảnh không tải được · " + photo.alt : "Ảnh không tải được");
  placeholder.textContent = "mộc";
  photo.replaceWith(placeholder);
}, true);

document.addEventListener("click", event => {
  const toggle = event.target.closest("[data-toggle-password]");
  if (!toggle) return;
  const input = toggle.previousElementSibling;
  if (!(input instanceof HTMLInputElement)) return;
  const hidden = input.type === "password";
  input.type = hidden ? "text" : "password";
  toggle.setAttribute("aria-label", hidden ? "Ẩn mật khẩu" : "Hiện mật khẩu");
  toggle.innerHTML = icon(hidden ? "eyeOff" : "eye", 17);
});

export function table(headers, rows, message = "Chưa có dữ liệu phù hợp") {
  if (!rows.length) return empty(message);
  return '<div class="table-wrap"><table><thead><tr>' +
    headers.map(title => '<th scope="col">' + esc(title) + "</th>").join("") +
    "</tr></thead><tbody>" + rows.map(row => "<tr>" + row.map(cell => "<td>" + cell + "</td>").join("") + "</tr>").join("") +
    "</tbody></table></div>";
}

export function pager(page, current = params(), pathname = location.pathname) {
  if (!page.limit || page.total <= page.limit) return "";
  const offset = Number(page.offset) || 0;
  const prev = offset > 0 ? link("← Trang trước", pathname + queryString({ ...current, offset: Math.max(0, offset - page.limit) }), "btn secondary") : "";
  const next = offset + page.limit < page.total ? link("Trang sau →", pathname + queryString({ ...current, offset: offset + page.limit }), "btn secondary") : "";
  return '<nav class="shop-pagination" aria-label="Phân trang">' + prev + "<span>Trang " +
    (Math.floor(offset / page.limit) + 1) + " / " + Math.ceil(page.total / page.limit) + "</span>" + next + "</nav>";
}

export function value(data, name) {
  return String(data.get(name) || "").trim();
}

export function toast(message, type = "success") {
  const node = $("#toast");
  node.textContent = message;
  node.className = "show " + type;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { node.className = ""; }, 4500);
}

export function go(path, message) {
  if (message) sessionStorage.setItem("moc-notice", message);
  location.assign(path);
}

export function refresh(message) {
  if (message) sessionStorage.setItem("moc-notice", message);
  location.reload();
}

export function formError(form, error) {
  const box = $(".form-error", form);
  if (!box) return toast(error.message, "error");
  box.hidden = false;
  box.textContent = error.message;
  const invalid = form.elements.namedItem(error.details?.field || "");
  invalid?.setAttribute?.("aria-invalid", "true");
  invalid?.focus?.();
}

export function bindForm(selector, handler) {
  const form = typeof selector === "string" ? $(selector) : selector;
  if (!form) return;
  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (form.dataset.busy) return;
    const data = new FormData(form);
    const buttons = $$('button[type="submit"]', form).filter(button => !button.disabled);
    const error = $(".form-error", form);
    if (error) error.hidden = true;
    $$("[aria-invalid]", form).forEach(input => input.removeAttribute("aria-invalid"));
    form.dataset.busy = "true";
    form.setAttribute("aria-busy", "true");
    buttons.forEach(button => { button.disabled = true; });
    try {
      await handler(data, form, event);
    } catch (problem) {
      formError(form, problem);
    } finally {
      delete form.dataset.busy;
      form.removeAttribute("aria-busy");
      buttons.forEach(button => { button.disabled = button.dataset.unavailable === "true"; });
    }
  });
}

export function listen(selector, callback, { root = document, type = "click" } = {}) {
  root.addEventListener(type, async event => {
    const target = event.target.closest(selector);
    if (!target || !root.contains(target) || target.dataset.busy) return;
    if (type === "click") event.preventDefault();
    target.dataset.busy = "true";
    target.setAttribute("aria-busy", "true");
    try {
      await callback(target, event);
    } catch (error) {
      if (type === "change" && target.type === "checkbox") target.checked = !target.checked;
      toast(error.message, "error");
    } finally {
      delete target.dataset.busy;
      target.removeAttribute("aria-busy");
    }
  });
}

export function dialog(title, body, setup) {
  const modal = $("#dialog");
  $("#dialog-title").textContent = title;
  $("#dialog-content").innerHTML = body;
  modal.showModal();
  setup?.();
}

export function confirm(title, description, execute, button = "Xác nhận") {
  dialog(title, '<form id="confirm-form"><p>' + esc(description) + "</p>" + errorBox +
    '<div class="actions end">' + action("Quay lại", 'data-close-dialog') + primary(button) + "</div></form>",
  () => bindForm("#confirm-form", execute));
}

export function mount(html, ready) {
  return { html, ready };
}
