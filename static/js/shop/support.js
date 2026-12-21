import { get, patch, post } from "./api.js";
import {
  action, area, badge, bindForm, choice, errorBox, esc, field, heading, link, listen, mount,
  options, pager, params, primary, refresh, table, TICKET_STATES, time, value,
} from "./ui.js";

const kinds = ["TU_VAN", "KHIEU_NAI", "GOP_Y", "HOAN_TIEN"];

export function ticketTable(page, base) {
  return table(["Mã yêu cầu", "Chủ đề", "Loại", "Ngày gửi", "Trạng thái", ""], page.items.map(item => [
    "#" + item.yeu_cau_ho_tro_id, esc(item.chu_de), esc(options(kinds).find(([key]) => key === item.loai)?.[1] || item.loai),
    time(item.gui_luc), badge(item.trang_thai), link("Chi tiết", base + item.yeu_cau_ho_tro_id + "/", "text-link"),
  ]), "Chưa có yêu cầu phù hợp") + pager(page);
}

function ticketFilters(search) {
  return '<form class="panel shop-filterbar" method="get">' + field("Tìm yêu cầu", "q", search.q, "search") +
    choice("Trạng thái", "trang_thai", options(TICKET_STATES, "Tất cả trạng thái"), search.trang_thai) +
    choice("Loại", "loai", options(kinds, "Tất cả loại"), search.loai) + primary("Lọc") + "</form>";
}

export function ticketPanel(item, { staff = false, readonly = false } = {}) {
  const info = item.lien_he;
  const detail = item.don_hang_id ? link("Xem đơn liên quan", (staff ? "/manage/orders/" : "/account/orders/") +
    item.don_hang_id + "/", "text-link") : "";
  return heading(item.chu_de, "Yêu cầu #" + item.yeu_cau_ho_tro_id + " · " + time(item.gui_luc), badge(item.trang_thai)) +
    '<div class="panel"><div class="actions">' + badge(item.loai) + (!readonly ? detail : "") + "</div>" +
    (info ? '<p class="contact-details">' + esc(info.ho_ten) + (info.email_lien_he ? " · " + esc(info.email_lien_he) : "") +
      (info.so_dien_thoai_lien_he ? " · " + esc(info.so_dien_thoai_lien_he) : "") + "</p>" : "") +
    '<p class="preserve">' + esc(item.noi_dung) + '</p></div><section class="panel"><h2>Trao đổi</h2>' +
    (item.trao_doi.length ? '<ol class="ticket-thread">' + item.trao_doi.map(reply =>
      '<li><div class="row-between"><strong>' + (reply.ben_gui === "KHACH_GUI" ? "Khách hàng" : "Mộc Fashion") +
      "</strong><small>" + time(reply.tao_luc) + "</small></div><p class=\"preserve\">" + esc(reply.noi_dung) + "</p>" +
      (staff ? '<div class="actions">' + badge(reply.trang_thai_gui) + (reply.trang_thai_gui === "THAT_BAI" ?
        action("Gửi lại", 'data-retry-reply="' + reply.trao_doi_ho_tro_id + '"', "text-btn") : "") + "</div>" : "") + "</li>").join("") +
      "</ol>" : "<p>Chưa có trao đổi.</p>") +
    (readonly ? "" : '<form id="ticket-reply">' + area("Nội dung phản hồi", "noi_dung", "", 'required maxlength="10000"') +
      errorBox + primary("Gửi phản hồi") + "</form>") + "</section>";
}

export async function customerTickets(id) {
  if (!id) {
    const search = params();
    const page = await get("support", search);
    return mount(heading("Yêu cầu hỗ trợ", "", link("Gửi yêu cầu", "/contact/", "btn primary")) +
      ticketFilters(search) + ticketTable(page, "/account/support/"));
  }
  const item = await get("support/" + id);
  return mount(ticketPanel(item), () => bindForm("#ticket-reply", async data => {
    await post("support/" + id + "/replies", { noi_dung: value(data, "noi_dung") });
    refresh("Đã gửi phản hồi.");
  }));
}

const transitions = {
  CHO_XU_LY: ["DANG_XU_LY", "CHUYEN_CAP_TREN"], DANG_XU_LY: ["DA_XU_LY", "CHUYEN_CAP_TREN"],
  CHUYEN_CAP_TREN: ["DANG_XU_LY", "DA_XU_LY"], DA_XU_LY: ["DANG_XU_LY"],
};

export async function staffTickets(id) {
  if (!id) {
    const search = params();
    const page = await get("management/support", search);
    return mount(heading("Hỗ trợ khách hàng") + ticketFilters(search) + ticketTable(page, "/manage/support/"));
  }
  const root = "management/support/" + id;
  const item = await get(root);
  return mount(ticketPanel(item, { staff: true }) + '<form class="panel shop-filterbar" id="ticket-status">' +
    choice("Chuyển trạng thái", "trang_thai", options([item.trang_thai, ...(transitions[item.trang_thai] || [])]), item.trang_thai) +
    primary("Cập nhật trạng thái") + errorBox + "</form>", () => {
    bindForm("#ticket-status", async data => {
      await patch(root, { trang_thai: value(data, "trang_thai") });
      refresh("Đã cập nhật yêu cầu.");
    });
    bindForm("#ticket-reply", async data => {
      const reply = await post(root + "/replies", { noi_dung: value(data, "noi_dung") });
      refresh(reply.trang_thai_gui === "THAT_BAI" ? "Đã lưu phản hồi. Gửi qua email chưa thành công." : "Đã lưu phản hồi.");
    });
    listen("[data-retry-reply]", async button => {
      const reply = await post(root + "/replies/" + button.dataset.retryReply + "/retry");
      refresh(reply.trang_thai_gui === "DA_GUI" ? "Đã gửi phản hồi." : "Chưa gửi được phản hồi. Hãy kiểm tra địa chỉ liên hệ.");
    });
  });
}

