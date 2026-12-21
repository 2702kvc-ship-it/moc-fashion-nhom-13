import { allPages, apiUrl, get, patch, post, queryString, remove } from "./api.js";
import {
  action, area, badge, bindForm, choice, confirm, dialog, empty, errorBox, esc, field, heading, label, link, listen,
  localDateTime, localDay, money, mount, options, pager, params, photo, primary, refresh, table, TASK_STATES, time, value,
} from "./ui.js";
import { ticketPanel, ticketTable } from "./support.js";
import { dashboardReport } from "./reports-dashboard.js";

const reports = {
  "tong-quan": "Tổng quan", "doanh-thu": "Doanh thu", "don-hang": "Đơn hàng",
  "ton-kho": "Tồn kho", "hieu-qua": "Hiệu quả xử lý",
};
const metrics = rows => '<div class="shop-metrics">' + rows.map(([title, stat]) =>
  "<div><span>" + esc(title) + "</span><strong>" + esc(stat) + "</strong></div>").join("") + "</div>";

const recentPeriod = days => ({
  tu_ngay: localDay(new Date(Date.now() - (days - 1) * 86400000)),
  den_ngay: localDay(),
});

function chart(items, isRevenue) {
  const key = isRevenue ? "tien_da_thu" : "so_don";
  const days = items.slice(-31);
  const max = Math.max(1, ...days.map(row => Number(row[key])));
  if (!days.length) return "";
  return '<section class="panel"><h2>' + (isRevenue ? "Khoản thu theo ngày" : "Đơn đặt theo ngày") +
    '</h2><div class="shop-chart">' + days.map(row => {
      const day = row.ngay.slice(5).split("-").reverse().join("/");
      const text = row.ngay + " · " + (isRevenue ? money(row[key]) : row[key] + " đơn");
      return '<div class="chart-day" title="' + esc(text) + '"><span class="chart-bar" style="height:' +
        Math.max(2, Math.round(Number(row[key]) / max * 100)) + '%"></span><small>' + esc(day) + "</small></div>";
    }).join("") + "</div></section>";
}

function reportDisplay(report, kind) {
  if (kind === "tong-quan") return dashboardReport(report);
  const { items } = report;
  if (kind === "doanh-thu") return metrics([["Tổng đã thu", money(report.tong_thu)],
    ["Giao dịch thành công", items.reduce((sum, row) => sum + row.so_giao_dich, 0)]]) + chart(items, true) +
    table(["Ngày", "Giao dịch", "Đã thu"], items.map(row => [esc(row.ngay), row.so_giao_dich, money(row.tien_da_thu)]));
  if (kind === "don-hang") return metrics([["Tổng đơn", report.tong_don], ["Hoàn thành", report.theo_trang_thai.HOAN_THANH],
    ["Đã hủy", report.theo_trang_thai.DA_HUY]]) + chart(items, false) +
    table(["Trạng thái hiện tại", "Số đơn"], Object.entries(report.theo_trang_thai).map(([state, count]) => [esc(label(state)), count])) +
    table(["Ngày đặt", "Số đơn"], items.map(row => [esc(row.ngay), row.so_don]));
  if (kind === "ton-kho") return metrics([["SKU", items.length], ["SKU dưới ngưỡng", report.so_sku_canh_bao],
    ["Bút toán trong kỳ", report.so_but_toan_trong_ky]]) + "<p>Tồn kho tại " + time(report.thoi_diem_ton) + ".</p>" +
    table(["SKU", "Tên sản phẩm", "Biến thể", "Tồn thực tế", "Đang giữ", "Khả dụng", "Cảnh báo"], items.map(row => [
      esc(row.sku), esc(row.ten_san_pham), esc(row.mau_sac + " / " + row.kich_co), row.ton_thuc_te, row.dang_giu, row.kha_dung, row.canh_bao ? "Dưới ngưỡng" : "—",
    ]));
  return metrics([["Đơn được tạo", report.so_don_tao], ["Khoản thu xác minh", report.so_giao_thu],
    ["Yêu cầu hỗ trợ", report.so_yeu_cau_ho_tro]]) + table(["Nhân viên", "Trạng thái xử lý", "Số thao tác"], items.map(row => [
    "#" + row.nguoi_thao_tac_id, esc(label(row.trang_thai_sau_id)), row.so_thao_tac,
  ]));
}

export async function reportsPage() {
  const search = params();
  const kind = Object.hasOwn(reports, search.loai) ? search.loai : "tong-quan";
  const overview = kind === "tong-quan";
  const defaults = recentPeriod(overview ? 90 : 30);
  const period = {
    tu_ngay: search.tu_ngay || defaults.tu_ngay,
    den_ngay: search.den_ngay || defaults.den_ngay,
  };
  const stockReport = kind === "ton-kho";
  const reportFilter = stockReport ? { danh_muc_id: search.danh_muc_id } : overview ? {} : { kenh: search.kenh };
  const query = { ...period, ...reportFilter };
  const categories = stockReport ? await get("categories") : [];
  let report;
  let error;
  try {
    report = await get("management/reports/" + kind, query);
  } catch (problem) {
    if (problem.status !== 400) throw problem;
    error = problem.message;
  }
  return mount(heading("Báo cáo", reports[kind], report ?
    link("Tải CSV", apiUrl("management/reports/" + kind, { ...query, format: "csv" }), "btn secondary") : "") +
    '<nav class="shop-tabs" aria-label="Loại báo cáo">' + Object.entries(reports).map(([key, name]) =>
      link(name, "/manage/reports/" + queryString({ loai: key, ...period }), key === kind ? "active" : "")).join("") +
    '</nav>' + (overview ? '<nav class="report-period-links" aria-label="Kỳ báo cáo nhanh">' + [7, 30, 90].map(days => {
      const range = recentPeriod(days);
      const active = range.tu_ngay === period.tu_ngay && range.den_ngay === period.den_ngay;
      return link(days + " ngày", "/manage/reports/" + queryString({ loai: kind, ...range }), active ? "active" : "");
    }).join("") + "</nav>" : "") +
    '<form class="panel shop-filterbar" method="get"><input type="hidden" name="loai" value="' + kind + '">' +
    field("Từ ngày", "tu_ngay", period.tu_ngay, "date", "required") + field("Đến ngày", "den_ngay", period.den_ngay, "date", "required") +
    (overview ? "" : stockReport ? choice("Danh mục", "danh_muc_id", [["", "Tất cả"], ...categories.map(row => [row.danh_muc_id, row.ten_danh_muc])],
      query.danh_muc_id) : choice("Kênh thanh toán", "kenh", options(["COD", "TRUC_TUYEN"], "Tất cả"), query.kenh)) +
    primary("Xem báo cáo") + "</form>" + (report ? reportDisplay(report, kind) : '<p class="form-error" role="alert">' + esc(error) + "</p>"));
}

function taskDialog(item, assignees, path) {
  const worker = item.nguoi_duoc_giao_id;
  const employees = assignees.map(row => [row.tai_khoan_id, row.email]);
  if (worker && !assignees.some(row => row.tai_khoan_id === worker)) {
    employees.unshift([worker, "Nhân viên #" + worker + " (không hoạt động)"]);
  }
  dialog(item.cong_viec_id ? "Chỉnh sửa công việc" : "Giao công việc",
    '<form id="task-form">' + field("Tên công việc", "ten_cong_viec", item.ten_cong_viec, "text", 'required maxlength="200"') +
    area("Nội dung", "noi_dung", item.noi_dung, 'required maxlength="10000"') +
    choice("Nhân viên thực hiện", "nguoi_duoc_giao_id", [["", "Chọn nhân viên"], ...employees], worker, "required") +
    field("Thời hạn (giờ Việt Nam)", "den_han_luc", localDateTime(item.den_han_luc), "datetime-local", "required") +
    (item.cong_viec_id ? choice("Tiến độ", "trang_thai", options(TASK_STATES), item.trang_thai) : "") + errorBox +
    '<div class="actions end">' + primary("Lưu công việc") + "</div></form>", () =>
    bindForm("#task-form", async data => {
      const deadline = value(data, "den_han_luc");
      const payload = { ten_cong_viec: value(data, "ten_cong_viec"), noi_dung: value(data, "noi_dung"),
        nguoi_duoc_giao_id: Number(data.get("nguoi_duoc_giao_id")), den_han_luc: deadline + ":00+07:00" };
      if (item.cong_viec_id) {
        if (deadline === localDateTime(item.den_han_luc)) delete payload.den_han_luc;
        if (payload.nguoi_duoc_giao_id === worker) delete payload.nguoi_duoc_giao_id;
        await patch(path + "/" + item.cong_viec_id, { ...payload, trang_thai: value(data, "trang_thai"), phien_ban: item.phien_ban });
      } else await post(path, payload);
      refresh("Đã lưu công việc.");
    }));
}

export async function tasksPage(account) {
  const manager = account.vai_tro === "QUAN_LY";
  const path = "management/" + (manager ? "tasks" : "my-tasks");
  const search = params();
  const [page, assignees] = await Promise.all([get(path, search), manager ? allPages("management/task-assignees") : []]);
  const who = new Map(assignees.map(row => [row.tai_khoan_id, row.email]));
  const taskCard = (item, state) => '<article class="task-card"><h3>' + esc(item.ten_cong_viec) +
    '</h3><p class="preserve">' + esc(item.noi_dung) + "</p><small>Hạn · " + time(item.den_han_luc) + "</small>" +
    (manager ? "<small>" + esc(who.get(item.nguoi_duoc_giao_id) || "Nhân viên #" + item.nguoi_duoc_giao_id) + "</small>" : "") +
    '<div class="actions">' + (manager && state !== "DA_HUY" ?
      action("Sửa", 'data-task-edit="' + item.cong_viec_id + '"', "text-btn") +
      action("Hủy", 'data-task-cancel="' + item.cong_viec_id + '"', "text-btn danger-text") : "") +
    (!manager && ["CHUA_THUC_HIEN", "DANG_THUC_HIEN"].includes(state) ? action(
      state === "CHUA_THUC_HIEN" ? "Bắt đầu" : "Hoàn thành", 'data-task-progress="' + item.cong_viec_id + '"', "text-btn") : "") +
    "</div></article>";
  return mount(heading(manager ? "Quản lý công việc" : "Công việc của tôi", "",
    manager ? action("Giao công việc", 'data-task-edit="new"', "primary") : "") +
    '<form class="panel shop-filterbar" method="get">' +
    choice("Tiến độ", "trang_thai", options(TASK_STATES, "Tất cả trạng thái"), search.trang_thai) +
    (manager ? choice("Nhân viên", "nguoi_duoc_giao_id", [["", "Tất cả nhân viên"], ...assignees.map(row =>
      [row.tai_khoan_id, row.email])], search.nguoi_duoc_giao_id) : "") + primary("Lọc") + "</form>" +
    (page.items.length ? '<div class="shop-taskboard">' + TASK_STATES.map(state => {
      const rows = page.items.filter(row => row.trang_thai === state);
      return '<section class="task-column"><h2>' + esc(label(state)) + ' <span>' + rows.length + "</span></h2>" +
        rows.map(row => taskCard(row, state)).join("") + "</section>";
    }).join("") + "</div>" + pager(page) : empty("Chưa có công việc phù hợp")), () => {
    const find = id => page.items.find(row => row.cong_viec_id === Number(id));
    listen("[data-task-edit]", button => taskDialog(find(button.dataset.taskEdit) || {}, assignees, path));
    listen("[data-task-cancel]", button => {
      const item = find(button.dataset.taskCancel);
      confirm("Hủy công việc?", item.ten_cong_viec, async () => {
        await remove(path + "/" + item.cong_viec_id, { phien_ban: item.phien_ban });
        refresh("Đã hủy công việc.");
      }, "Hủy công việc");
    });
    listen("[data-task-progress]", async button => {
      const item = find(button.dataset.taskProgress);
      await patch(path + "/" + item.cong_viec_id, {
        phien_ban: item.phien_ban, trang_thai: item.trang_thai === "CHUA_THUC_HIEN" ? "DANG_THUC_HIEN" : "HOAN_THANH",
      });
      refresh("Đã cập nhật tiến độ.");
    });
  });
}

export async function feedbackPage(kind, id) {
  if (kind === "ho-tro" && id) return mount(ticketPanel(await get("management/feedback/ho-tro/" + id), { readonly: true }));
  if (kind === "danh-gia" && id) {
    const item = await get("management/feedback/danh-gia/" + id);
    return mount(heading("Đánh giá #" + id, item.ten_san_pham, badge(item.trang_thai)) +
      '<article class="panel"><h2>' + esc(item.nguoi_gui) + '</h2><p class="stars">' + "★".repeat(item.so_sao) +
      "☆".repeat(5 - item.so_sao) + "</p><p>" + esc(item.ma_don_hang) + " · " + time(item.tao_luc) +
      '</p><p class="preserve">' + esc(item.noi_dung) + '</p><div class="review-photos">' +
      item.anh.map(image => photo(image.url, "Ảnh đánh giá")).join("") + "</div></article>");
  }
  const search = params();
  const tickets = search.loai_phan_hoi === "ho-tro";
  const page = await get("management/feedback", search);
  return mount(heading("Phản hồi khách hàng") + '<nav class="shop-tabs" aria-label="Loại phản hồi">' +
    link("Đánh giá", "/manage/feedback/", !tickets ? "active" : "") +
    link("Hỗ trợ chuyển cấp và góp ý", "/manage/feedback/?loai_phan_hoi=ho-tro", tickets ? "active" : "") +
    '</nav><form class="panel shop-filterbar" method="get">' +
    (tickets ? '<input type="hidden" name="loai_phan_hoi" value="ho-tro">' : "") +
    field("Người gửi hoặc nội dung", "q", search.q, "search") +
    (!tickets ? choice("Điểm", "so_sao", [["", "Tất cả"], ...[5, 4, 3, 2, 1].map(stars => [stars, stars + " sao"])], search.so_sao) : "") +
    primary("Lọc") + "</form>" + (tickets ? ticketTable(page, "/manage/feedback/ho-tro/") :
      metrics([["Điểm trung bình", page.diem_trung_binh + " / 5"], ["Lượt công khai", page.so_luot]]) +
      table(["Người gửi", "Sản phẩm", "Điểm", "Thời gian", "Hiển thị", ""], page.items.map(item => [
        esc(item.nguoi_gui), esc(item.ten_san_pham), item.so_sao + " / 5", time(item.tao_luc), badge(item.trang_thai),
        link("Chi tiết", "/manage/feedback/danh-gia/" + item.danh_gia_id + "/", "text-link"),
      ])) + pager(page)));
}

