import { esc, money, table, time } from "./ui.js";

const number = new Intl.NumberFormat("vi-VN");
const count = value => number.format(value);
const compact = new Intl.NumberFormat("vi-VN", { notation: "compact", maximumFractionDigits: 1 });
const units = { ngay: "Theo ngày", tuan: "Theo nhóm 7 ngày", thang: "Theo tháng" };
const date = value => value.split("-").reverse().join("/");

function periodLabel(row) {
  return row.tu_ngay === row.den_ngay ? date(row.tu_ngay) : date(row.tu_ngay) + " – " + date(row.den_ngay);
}

function metricCards(rows) {
  return '<div class="shop-metrics report-metrics">' + rows.map(([label, value, note]) =>
    "<div><span>" + esc(label) + "</span><strong>" + esc(value) + "</strong><small>" + esc(note) +
    "</small></div>").join("") + "</div>";
}

function trendChart(items, unit, { key, title, color, format }) {
  const values = items.map(row => Number(row[key]));
  const high = Math.max(0, ...values);
  const low = Math.min(0, ...values);
  const span = high - low;
  const gap = Math.ceil(items.length / 8);
  const plot = span ? '<div class="report-plot-scroll" tabindex="0" aria-label="' + esc(title) +
    '"><div class="report-plot" style="--report-points:' + items.length + '" aria-hidden="true">' +
    '<div class="report-axis"><span>' + compact.format(high) + "</span><span>" + compact.format((high + low) / 2) +
    "</span><span>" + compact.format(low) + '</span></div><div class="report-plot-stage">' +
    items.map((row, index) => {
      const value = values[index];
      const bottom = (Math.min(0, value) - low) / span * 100;
      const height = Math.abs(value) / span * 100;
      const shortLabel = unit === "thang" ? row.tu_ngay.slice(5, 7) + "/" + row.tu_ngay.slice(0, 4) :
        row.tu_ngay.slice(5).split("-").reverse().join("/");
      return '<div class="report-plot-point" title="' + esc(periodLabel(row) + " · " + format(row[key])) + '">' +
        '<span class="report-plot-bar report-' + color + '" style="bottom:' + bottom + "%;height:" + height + '%"></span>' +
        (index % gap === 0 ? "<small>" + esc(shortLabel) + "</small>" : "") + "</div>";
    }).join("") + "</div></div></div>" :
    '<p class="report-empty">Chưa có số liệu phát sinh trong kỳ này.</p>';
  return '<section class="panel report-card"><div class="report-card-heading"><h2>' + esc(title) +
    '</h2><span>' + esc(units[unit]) + "</span></div>" + plot + "</section>";
}

function ranking(title, hint, rows, color) {
  const max = Math.max(1, ...rows.map(row => Number(row.amount)));
  return '<section class="panel report-card"><div class="report-card-heading"><h2>' + esc(title) +
    '</h2><span>' + esc(hint) + "</span></div>" + (rows.length ?
    '<ol class="report-ranking">' + rows.map(row => "<li><div><strong>" + esc(row.name) +
      "</strong><b>" + esc(row.total) + "</b></div>" +
      '<span class="report-ranking-track" aria-hidden="true"><span class="report-' + color + '" style="width:' +
      (Number(row.amount) / max * 100) + '%"></span></span><small>' + esc(row.detail) + "</small></li>").join("") +
    "</ol>" : '<p class="report-empty">Chưa có dữ liệu để xếp hạng trong kỳ này.</p>') + "</section>";
}

export function dashboardReport(report) {
  const { items, don_vi_thoi_gian: unit, ton_hien_tai: stock } = report;
  const charts = [
    { key: "tien_da_thu", title: "Tiền thực thu (₫)", color: "revenue", format: money },
    { key: "so_don", title: "Đơn được đặt", color: "orders", format: count },
    { key: "so_luong_ban", title: "Hàng đã bán (đơn vị)", color: "sales", format: count },
    { key: "ton_cuoi_ky", title: "Tồn kho cuối kỳ (đơn vị)", color: "stock", format: count },
  ];
  const customers = report.top_khach_hang.map(row => ({
    name: row.ho_ten, amount: row.tien_da_thu, total: money(row.tien_da_thu),
    detail: count(row.so_don_da_thu) + " đơn đã thu · Lần thu gần nhất " + time(row.mua_gan_nhat_luc),
  }));
  const products = report.top_san_pham.map(row => ({
    name: row.ten_san_pham, amount: row.so_luong_ban, total: count(row.so_luong_ban), detail: "Đơn vị giao thành công",
  }));
  return '<div class="report-dashboard">' + metricCards([
    ["Tiền thực thu", money(report.tong_thu), money(report.thu_trung_binh) + " bình quân / đơn đã thu"],
    ["Đơn được đặt", count(report.tong_don), count(report.so_don_huy) + " đơn đã hủy"],
    ["Hàng đã bán", count(report.tong_giao_thanh_cong), "Đơn vị giao thành công trong kỳ"],
    ["Khách đã mua", count(report.so_khach_mua), count(report.so_khach_mua_lai) + " khách có từ 2 đơn đã thu"],
  ]) + '<div class="report-chart-grid">' + charts.map(chart => trendChart(items, unit, chart)).join("") + "</div>" +
    '<details class="panel report-data"><summary>Xem bảng số liệu theo kỳ</summary>' +
    table(["Kỳ", "Tiền thực thu", "Giao dịch", "Đơn đặt", "Đã bán", "Tồn cuối kỳ"], items.map(row => [
      esc(periodLabel(row)), money(row.tien_da_thu), count(row.so_giao_dich), count(row.so_don),
      count(row.so_luong_ban), count(row.ton_cuoi_ky),
    ])) + "</details>" +
    '<section class="panel report-card"><div class="report-card-heading"><h2>Tồn kho hiện tại</h2><span>' +
    esc(time(stock.thoi_diem)) + '</span></div><dl class="report-stock">' + [
      ["Tồn thực tế", stock.ton_thuc_te], ["Đang giữ cho đơn", stock.dang_giu],
      ["Khả dụng", stock.kha_dung], ["SKU chạm ngưỡng cảnh báo", stock.so_sku_canh_bao],
    ].map(([label, value]) => "<div><dt>" + esc(label) + "</dt><dd>" + esc(count(value)) + "</dd></div>").join("") +
    '</dl></section><div class="report-chart-grid">' +
    ranking("Khách hàng chi tiêu cao", "Top 10 theo tiền thực thu trong kỳ", customers, "revenue") +
    ranking("Sản phẩm bán chạy", "Top 10 theo số lượng giao thành công", products, "sales") + "</div>" +
    '<p class="report-method muted-text">Tiền thực thu lấy theo thời điểm giao dịch thành công, gồm phí giao hàng và tính trước hoàn tiền. ' +
    "Đơn đặt tính theo ngày đặt. Hàng bán tính theo ngày giao thành công. Tồn cuối kỳ tính từ sổ nhập xuất kho.</p></div>";
}
