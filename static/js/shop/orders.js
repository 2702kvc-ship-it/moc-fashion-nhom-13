import { get, post } from "./api.js";
import { confirmReviewDeletion, openReviewDialog } from "./review-form.js?v=10";
import {
  action, area, badge, bindForm, confirm, dialog, errorBox, esc, heading,
  icon, label, link, listen, money, mount, primary, refresh, table, time, value,
} from "./ui.js";

const cancellable = new Set(["CHO_THANH_TOAN", "CHO_XAC_NHAN", "DANG_XU_LY"]);
const flowSteps = [
  ["CHO_XAC_NHAN", "Chờ xác nhận", "bag"],
  ["DANG_XU_LY", "Đang xử lý", "box"],
  ["DANG_GIAO", "Đang giao", "truck"],
  ["GIAO_THANH_CONG", "Đã giao", "shield"],
  ["HOAN_THANH", "Hoàn thành", "check"],
];

function orderTimeline(stage) {
  if (["DA_HUY", "HET_HAN", "GIAO_THAT_BAI"].includes(stage)) return "";
  const idx = stage === "CHO_THANH_TOAN" ? -1 : flowSteps.findIndex(([key]) => key === stage);
  return '<div class="panel"><div class="order-timeline">' +
    flowSteps.map(([, title, iconName], stepIndex) =>
      '<div class="' + (idx >= stepIndex ? "done" : "") + '"><span>' + icon(iconName, 17) +
      "</span><small>" + esc(title) + "</small></div>").join("") +
    "</div></div>";
}

export function orderPanels(order, actions = "", extraLine = () => "") {
  const address = order.giao_nhan;
  const stage = order.trang_thai_don_hang_id;
  return heading(order.ma_don_hang, "Đặt lúc " + time(order.dat_luc), badge(stage)) +
    orderTimeline(stage) +
    '<div class="order-detail-grid"><section><div class="panel"><h2>Sản phẩm</h2>' +
    '<ul class="shop-order-items">' + order.items.map(item => "<li><div><h3>" + link(item.ten_san_pham, "/products/" + item.san_pham_id + "/?bien_the_id=" + item.bien_the_san_pham_id) +
      '</h3><span class="variant-pill">' + esc(item.mau_sac + " / " + item.kich_co) + "</span><small>" +
      esc(item.sku) + " · Số lượng " + item.so_luong + "</small>" +
      (Number(item.tien_giam) ? '<small class="discount">Giảm ' + money(item.tien_giam) + "</small>" : "") + extraLine(item) +
      "</div><strong>" + money(Number(item.don_gia_ban_dau) * item.so_luong - Number(item.tien_giam)) +
      "</strong></li>").join("") + '</ul><div class="shop-totals"><span>Phí vận chuyển</span><b>' + money(order.phi_van_chuyen) +
    '</b></div><div class="shop-totals total"><span>Tổng tiền</span><strong>' + money(order.tong_tien) + "</strong></div></div>" +
    '<div class="panel"><h2>Thanh toán</h2><p>' + esc(label(order.kenh_thanh_toan)) +
    "</p>" + (order.thanh_toan.length ? table(["Phương thức", "Số tiền", "Trạng thái", "Mã giao dịch"],
      order.thanh_toan.map(payment => [esc(label(payment.nha_cung_cap || payment.phuong_thuc)), money(payment.so_tien),
        badge(payment.trang_thai), esc(payment.ma_giao_dich_doi_tac || "—")])) : "") + "</div>" +
    (order.yeu_cau_huy.length ? '<div class="panel"><h2>Yêu cầu hủy</h2>' + order.yeu_cau_huy.map(item =>
      '<div class="shop-cancel-entry">' + badge(item.trang_thai) + "<small>" + time(item.gui_luc) + "</small><p>" + esc(item.ly_do) +
      "</p>" + (item.ly_do_tu_choi ? "<p>Lý do từ chối · " + esc(item.ly_do_tu_choi) + "</p>" : "") + "</div>").join("") + "</div>" : "") +
    '</section><aside><div class="panel"><h2>Giao nhận</h2>' + (address ?
      "<strong>" + esc(address.ho_ten) + "</strong><p>" + esc(address.so_dien_thoai_lien_he) + "<br>" + esc(address.dia_chi) +
      "</p>" : "") + "<p>" + esc(label(order.phuong_thuc_van_chuyen)) + "</p>" +
      (order.ghi_chu ? '<p class="preserve">' + esc(order.ghi_chu) + "</p>" : "") + "</div>" +
    '<div class="panel"><h2>Tiến độ đơn</h2><ol class="timeline-list">' + order.lich_su.map(event =>
      "<li><b>" + esc(label(event.trang_thai_sau_id)) + "</b><small>" + time(event.chuyen_trang_thai_luc) + "</small>" +
      (event.ghi_chu ? "<p>" + esc(event.ghi_chu) + "</p>" : "") + "</li>").join("") + "</ol></div>" +
    (actions ? '<div class="panel shop-order-actions">' + actions + "</div>" : "") + "</aside></div>";
}

export async function customerOrder(id) {
  const order = await get("orders/" + id);
  const stage = order.trang_thai_don_hang_id;
  const pendingCancel = order.yeu_cau_huy.some(item => item.trang_thai === "CHO_XU_LY");
  const actions = [
    stage === "CHO_THANH_TOAN" ? link("Thanh toán", "/payment/" + id + "/", "btn primary full") : "",
    cancellable.has(stage) && !pendingCancel ? action("Yêu cầu hủy", "data-cancel-order", "secondary full") : "",
    stage === "GIAO_THANH_CONG" ? action("Xác nhận đã nhận hàng", "data-order-action=receive", "primary full") : "",
    !cancellable.has(stage) ? action("Mua lại", "data-order-action=buy-again", "secondary full") : "",
    link("Liên hệ về đơn này", "/contact/?don_hang_id=" + id, "text-link"),
  ].join("");

  const reviewable = line => stage === "HOAN_THANH" && (!line.danh_gia_id || line.danh_gia_co_the_sua_xoa) ?
    '<div class="actions">' + action(line.danh_gia ? "Sửa đánh giá" : "Viết đánh giá",
      'data-review-line="' + line.chi_tiet_don_hang_id + '"', "text-btn") +
    (line.danh_gia ? action("Xóa đánh giá", 'data-delete-review="' + line.chi_tiet_don_hang_id + '"', "text-btn danger-text") : "") +
    "</div>" : "";
  return mount(orderPanels(order, actions, reviewable), () => {
    listen("[data-cancel-order]", () => dialog("Yêu cầu hủy đơn",
      '<form id="cancel-form">' + area("Lý do hủy", "ly_do", "", 'required maxlength="1000"') +
      errorBox + '<div class="actions end">' + primary("Gửi yêu cầu") + "</div></form>",
    () => bindForm("#cancel-form", async data => {
      await post("orders/" + id + "/actions/cancel", { ly_do: value(data, "ly_do") });
      refresh("Đã gửi yêu cầu hủy. Nhân viên sẽ xem xét.");
    })));
    listen("[data-order-action]", button => {
      const act = button.dataset.orderAction;
      confirm(act === "receive" ? "Xác nhận đã nhận hàng?" : "Mua lại sản phẩm?",
        act === "receive" ? "Đơn hoàn thành sẽ mở tính năng đánh giá." : "Các SKU còn đủ số lượng sẽ được thêm vào giỏ.",
        async () => {
          const result = await post("orders/" + id + "/actions/" + act);
          if (act === "receive") refresh("Đã xác nhận nhận hàng.");
          else {
            sessionStorage.setItem("moc-notice", "Đã thêm " + result.da_them.length + " SKU, bỏ qua " + result.bo_qua.length + " SKU.");
            location.assign("/cart/");
          }
        });
    });
    listen("[data-review-line]", button => {
      const item = order.items.find(line => line.chi_tiet_don_hang_id === Number(button.dataset.reviewLine));
      openReviewDialog(id, item.chi_tiet_don_hang_id, item.danh_gia, item.ten_san_pham, refresh);
    });
    listen("[data-delete-review]", button => confirmReviewDeletion(id, button.dataset.deleteReview, refresh));
  });
}
