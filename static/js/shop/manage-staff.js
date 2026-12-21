import { get, post } from "./api.js";
import {
  action, area, badge, bindForm, choice, confirm, dialog, errorBox, esc, field, heading, label, link, listen,
  mount, options, ORDER_STATES, pager, params, primary, refresh, table, time, value,
} from "./ui.js";
import { orderPanels } from "./orders.js";
export { staffTickets } from "./support.js";

const NEXT = {
  CHO_XAC_NHAN: [["DANG_XU_LY", "Tiếp nhận đơn"]],
  DANG_XU_LY: [["DANG_GIAO", "Bàn giao vận chuyển"]],
  DANG_GIAO: [["GIAO_THANH_CONG", "Xác nhận giao thành công"], ["GIAO_THAT_BAI", "Ghi nhận giao thất bại"]],
  GIAO_THAT_BAI: [["DANG_GIAO", "Giao lại"]],
};

function useDialog(title, fields, handler, submit = "Lưu thay đổi") {
  dialog(title, '<form id="staff-edit-form">' + fields + errorBox +
    '<div class="actions end">' + primary(submit) + "</div></form>", () => bindForm("#staff-edit-form", handler));
}

export async function staffOrders(id) {
  if (!id) {
    const search = params();
    const page = await get("management/orders", search);
    return mount(heading("Đơn hàng") + '<form class="panel shop-filterbar" method="get">' +
      field("Mã đơn hoặc tên sản phẩm", "q", search.q, "search") +
      choice("Trạng thái", "trang_thai", options(ORDER_STATES, "Tất cả trạng thái"), search.trang_thai) +
      choice("Yêu cầu hủy", "cho_huy", [["", "Tất cả"], ["1", "Đang chờ hủy"]], search.cho_huy) + primary("Lọc") + "</form>" +
      table(["Mã đơn", "Ngày đặt", "Kênh thanh toán", "Trạng thái", ""], page.items.map(order => [
        esc(order.ma_don_hang), time(order.dat_luc), esc(label(order.kenh_thanh_toan)),
        badge(order.trang_thai_don_hang_id), link("Chi tiết", "/manage/orders/" + order.don_hang_id + "/", "text-link"),
      ])) + pager(page));
  }

  const path = "management/orders/" + id;
  const order = await get(path);
  const stage = order.trang_thai_don_hang_id;
  const cancel = order.yeu_cau_huy.some(item => item.trang_thai === "CHO_XU_LY");
  const statusActions = cancel ? "" : (NEXT[stage] || []).map(([key, name]) =>
    action(name, 'data-order-state="' + key + '"', key === "GIAO_THAT_BAI" ? "secondary full" : "primary full")).join("");
  const actions = statusActions + (cancel ? action("Duyệt yêu cầu hủy", "data-cancel-approve", "primary full") +
    action("Từ chối yêu cầu hủy", "data-cancel-refuse", "secondary full") : "") +
    (stage === "GIAO_THAT_BAI" ? action("Nhận hàng hoàn về kho", "data-stock-return", "secondary full") : "");
  const reconcilable = order.thanh_toan.filter(item => item.co_the_doi_soat);
  return mount(link("← Danh sách đơn hàng", "/manage/orders/", "text-link") + orderPanels(order, actions) +
    (reconcilable.length ? '<section class="panel"><h2>Đối soát thanh toán</h2>' +
      reconcilable.map(item => action(
        label(item.nha_cung_cap) + " · #" + item.thanh_toan_id, 'data-staff-reconcile="' + item.thanh_toan_id + '"'
      )).join("") + "</section>" : ""), () => {
    listen("[data-order-state]", button => {
      const next = button.dataset.orderState;
      const cod = next === "GIAO_THANH_CONG" && order.kenh_thanh_toan === "COD" && Number(order.tong_tien) > 0;
      const failed = next === "GIAO_THAT_BAI";
      useDialog(label(next), (cod ? field("Mã biên nhận COD", "receipt", "", "text", 'required maxlength="100"') : "") +
        area(failed ? "Lý do giao thất bại" : "Ghi chú (tùy chọn)", "ghi_chu", "", (failed ? "required " : "") + 'maxlength="1000"'),
      async data => {
        await post(path + "/state", { trang_thai: next, ghi_chu: value(data, "ghi_chu") || null,
          ma_bien_nhan_cod: value(data, "receipt") || null });
        refresh("Đã cập nhật trạng thái đơn.");
      });
    });
    listen("[data-cancel-approve]", () => confirm("Chấp nhận hủy đơn?", "Hàng đang giữ sẽ được giải phóng. Đơn đã thu tiền sẽ tạo yêu cầu hoàn tiền.",
      async () => {
        await post(path + "/cancel-decision", { chap_nhan: true });
        refresh("Đã chấp nhận yêu cầu hủy.");
      }, "Chấp nhận hủy"));
    listen("[data-cancel-refuse]", () => useDialog("Từ chối yêu cầu hủy",
      area("Lý do từ chối", "ly_do_tu_choi", "", 'required maxlength="1000"'), async data => {
        await post(path + "/cancel-decision", { chap_nhan: false, ly_do_tu_choi: value(data, "ly_do_tu_choi") });
        refresh("Đã gửi quyết định từ chối.");
      }, "Từ chối yêu cầu"));
    listen("[data-stock-return]", () => useDialog("Nhận hàng hoàn về kho",
      choice("Sản phẩm đã nhận", "bien_the_san_pham_id", order.items.map(item => [item.bien_the_san_pham_id, item.ten_san_pham + " · " + item.sku])) +
      field("Số lượng đã nhận", "so_luong", 1, "number", 'required min="1" max="1000000"') +
      area("Lý do", "ly_do", "", 'required maxlength="1000"'), async data => {
        await post(path + "/return", {
          bien_the_san_pham_id: Number(data.get("bien_the_san_pham_id")), so_luong: Number(data.get("so_luong")), ly_do: value(data, "ly_do"),
        });
        refresh("Đã ghi nhận hàng hoàn.");
      }));
    listen("[data-staff-reconcile]", async button => {
      await post(path + "/payments/" + button.dataset.staffReconcile);
      refresh("Đã tra cứu giao dịch.");
    });
  });
}

const movementLabel = { NHAP: "Nhập kho", XUAT: "Xuất kho", DIEU_CHINH: "Điều chỉnh", NHAN_HANG_HOAN: "Nhận hàng hoàn" };

export async function inventoryPage(id) {
  const search = params();
  if (!id) {
    const page = await get("management/inventory", search);
    return mount(heading("Tồn kho") + '<form class="panel shop-filterbar" method="get">' +
      field("Tìm theo SKU hoặc tên", "q", search.q, "search") + primary("Tìm kiếm") + "</form>" +
      table(["SKU", "Sản phẩm", "Tồn thực tế", "Đang giữ", "Khả dụng", "Tình trạng", ""], page.items.map(item => [
        esc(item.sku), esc(item.ten_san_pham + " · " + item.mau_sac + " / " + item.kich_co), item.ton_thuc_te, item.dang_giu, item.kha_dung,
        badge(item.canh_bao ? "CHO_XAC_NHAN" : "HOAT_DONG", item.canh_bao ? "Dưới ngưỡng" : "Đủ tồn"),
        link("Xem sổ kho", "/manage/inventory/" + item.bien_the_san_pham_id + "/", "text-link"),
      ])) + pager(page));
  }

  const path = "management/inventory/" + id + "/movements";
  const page = await get(path, search);
  return mount(link("← Tồn kho", "/manage/inventory/", "text-link") + heading("Sổ kho · " + page.sku, page.ten_san_pham,
    action("Ghi biến động", "data-stock-move", "primary")) +
    '<div class="shop-metrics"><div><span>Tồn thực tế</span><strong>' + page.ton_thuc_te +
    "</strong></div><div><span>Đang giữ</span><strong>" + page.dang_giu + "</strong></div><div><span>Khả dụng</span><strong>" +
    page.kha_dung + "</strong></div></div>" +
    table(["Thời điểm", "Loại", "Chênh lệch", "Người thao tác", "Ghi chú"], page.items.map(item => [
      time(item.ghi_so_luc), esc(movementLabel[item.loai]), (item.chenh_lech > 0 ? "+" : "") + item.chenh_lech,
      item.nguoi_thao_tac_id ? "#" + item.nguoi_thao_tac_id : "Hệ thống", esc(item.ly_do),
    ])) + pager(page), () => listen("[data-stock-move]", () => useDialog("Ghi biến động kho",
    choice("Loại biến động", "loai", Object.entries(movementLabel).filter(([key]) => key !== "NHAN_HANG_HOAN")) +
    field("Số lượng thay đổi", "chenh_lech", "", "number", 'required min="-1000000" max="1000000"') +
    "<p>Nhập số dương để tăng tồn hoặc số âm để giảm tồn.</p>" +
    area("Lý do", "ly_do", "", 'required maxlength="1000"'), async data => {
      await post(path, { loai: value(data, "loai"), chenh_lech: Number(data.get("chenh_lech")), ly_do: value(data, "ly_do") });
      refresh("Đã ghi biến động kho.");
    })));
}

