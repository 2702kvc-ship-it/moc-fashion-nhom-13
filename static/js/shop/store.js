import { get, patch, post, queryString, remove } from "./api.js";
import { bindCheckoutLocation, checkoutLocationFields } from "./checkout-location.js?v=2";
import { isSimulatedPayment, paymentChoices } from "./payment-options.js?v=9";
import { confirmReviewDeletion, openReviewDialog, reviewFields, submitReview } from "./review-form.js?v=10";
import {
  $, $$, action, area, badge, bindForm, choice, confirm, empty, errorBox, esc, field,
  go, heading, icon, label, link, listen, money, mount, pager, params, photo, primary, refresh,
  safeUrl, swatchColor, time, toast, value,
} from "./ui.js";

export function loginUrl(next = location.pathname + location.search) {
  return "/login/" + queryString({ next });
}

const FREE_SHIP_THRESHOLD = 799000;

const productPath = item => "/products/" + item.san_pham_id + "/" +
  queryString({ bien_the_id: item.bien_the_san_pham_id });

const sizeOrder = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL"];
const sizeRank = size => {
  const index = sizeOrder.indexOf(size.toUpperCase());
  return index < 0 ? sizeOrder.length : index;
};

const categoryThumbs = {
  "áo sơ mi": "/static/img/p1.jpg",
  "đầm": "/static/img/p2.jpg",
  "quần dài": "/static/img/p3.jpg",
  "áo thun": "/static/img/p4.jpg",
  "áo khoác": "/static/img/p5.jpg",
  "túi và phụ kiện": "/static/img/p6.jpg",
  "chân váy": "/static/img/p7.jpg",
  "đồ dệt kim": "/static/img/p8.jpg",
};

function categoryThumb(name, index) {
  const key = String(name || "").trim().toLowerCase();
  return categoryThumbs[key] || "/static/img/p" + ((index % 8) + 1) + ".jpg";
}

function productCard(item) {
  const colors = Array.isArray(item.mau_sac) ? item.mau_sac : [];
  const dots = colors.slice(0, 4).map(color =>
    '<span title="' + esc(color) + '" style="background:' + swatchColor(color) + '"></span>').join("");
  const extraColors = colors.length > 4 ? "<small>+" + (colors.length - 4) + "</small>" : "";
  return '<article class="product-card"><a class="product-visual" href="' + productPath(item) + '">' +
    photo(item.anh?.[0]?.url, item.ten_san_pham) +
    (item.co_khuyen_mai ? '<span class="product-promo-tag">Ưu đãi</span>' : "") +
    (item.kha_dung <= 0 ? '<span class="sold-out">Hết hàng</span>' : "") +
    (item.so_bien_the > 1 ? '<span class="product-variant-badge">' + item.so_bien_the + " phiên bản</span>" : "") +
    '</a><div class="product-caption"><span class="product-category"><span>' + esc(item.ten_danh_muc) + "</span>" +
    (item.thuong_hieu ? "<span>" + esc(item.thuong_hieu) + "</span>" : "") +
    "</span><h3>" + link(item.ten_san_pham, productPath(item)) + "</h3>" +
    (colors.length ? '<div class="color-dots">' + dots + extraColors +
      "<small>" + (item.kha_dung > 0 ? "Sẵn sàng" : "Tạm hết") + "</small></div>" : "") +
    '<div class="product-footer-row"><div class="prices"><strong>' +
    (item.gia_thap_nhat !== item.gia_cao_nhat ? "Từ " : "") + money(item.gia_thap_nhat) + "</strong></div>" +
    '<span class="stock-pill ' + (item.kha_dung > 0 ? "" : "out") + '">' +
    (item.kha_dung > 0 ? "Còn hàng" : "Hết hàng") + "</span></div></div></article>";
}

function productGrid(items, css = "") {
  return items.length ? '<div class="product-grid ' + css + '">' + items.map(productCard).join("") + "</div>" :
    empty("Không tìm thấy sản phẩm phù hợp", link("Xem tất cả sản phẩm", "/products/", "btn primary"));
}

function promoCard(item) {
  const discount = item.hinh_thuc === "PHAN_TRAM" ? Number(item.gia_tri_giam) + "%" : money(item.gia_tri_giam);
  const conditions = [
    Number(item.gia_tri_don_toi_thieu) ? "Đơn từ " + money(item.gia_tri_don_toi_thieu) : "Mọi đơn hàng",
    item.muc_giam_toi_da ? "Tối đa " + money(item.muc_giam_toi_da) : "",
    "HSD: " + time(item.ket_thuc_luc),
  ].filter(Boolean);
  return '<article class="voucher"><div class="voucher-icon">' + icon("ticket", 26) + '<small>MỘC</small></div>' +
    '<div class="voucher-content"><div><h3>Giảm ' + esc(discount) + "</h3><p>" +
    esc(item.ten_chuong_trinh) + "</p><small>" + esc(conditions.join(" · ")) + '</small></div><div class="voucher-code">' +
    (item.ma_giam_gia ? "<b>" + esc(item.ma_giam_gia) + "</b>" +
      action("Sao chép mã", 'data-copy="' + esc(item.ma_giam_gia) + '"', "secondary") :
      "<b>Tự động áp dụng trên SKU đủ điều kiện</b>") + "</div></div></article>";
}

export async function home() {
  const [products, categories, promos] = await Promise.all([
    get("products", { limit: 8 }), get("categories"), get("promotions", { limit: 2 }),
  ]);
  const categoryCards = categories.slice(0, 8).map((category, index) =>
    '<a class="category-card" href="/products/' + queryString({ danh_muc_id: category.danh_muc_id }) + '"><div>' +
    photo(categoryThumb(category.ten_danh_muc, index), category.ten_danh_muc) + "</div><h3>" +
    esc(category.ten_danh_muc) + "</h3><span>Khám phá →</span></a>").join("");
  const quickCats = categories.slice(0, 4).map(category =>
    link(category.ten_danh_muc, "/products/" + queryString({ danh_muc_id: category.danh_muc_id }))).join("");
  const tabCats = categories.slice(0, 5).map(category =>
    '<button type="button" class="chip-tab" data-home-cat="' + category.danh_muc_id + '">' +
    esc(category.ten_danh_muc) + "</button>").join("");

  return mount(
    '<section class="hero shop-hero"><div class="hero-copy">' +
    '<span class="hero-badge">' + icon("sparkles", 14) + " BỘ SƯU TẬP MỚI · MỘC STUDIO</span>" +
    "<h1>Đẹp theo cách<br><em>của riêng bạn.</em></h1>" +
    "<p>Những món đồ dễ mặc, chất liệu thoáng nhẹ và bảng màu nâu – kem ấm áp để đồng hành cùng bạn mỗi ngày.</p>" +
    '<div class="hero-cta-row">' + link("Khám phá bộ sưu tập →", "/products/", "btn primary") +
    link("Săn mã ưu đãi", "/promotions/", "btn secondary") + "</div>" +
    '<div class="hero-trust"><span>' + icon("check", 15) + " Kiểm tra hàng</span><span>" +
    icon("refresh", 15) + " Đổi trả 7 ngày</span><span>" + icon("truck", 15) + " Freeship từ 799k</span></div>" +
    (quickCats ? '<div class="hero-quick-tags"><span>Gợi ý:</span>' + quickCats + "</div>" : "") +
    '</div><div class="hero-image">' +
    photo("/static/img/hero.jpg", "Bộ sưu tập thời trang Mộc", "", true) +
    '<div class="hero-float-card"><strong>Mộc Fashion Studio</strong><span>Tone nâu tự nhiên · Giao nhanh toàn quốc</span></div>' +
    "</div></section>" +
    '<section class="container services">' +
    '<a href="/products/">' + icon("truck", 24) + "<div><b>Miễn phí vận chuyển</b><span>Đơn hàng từ 799.000₫</span></div></a>" +
    '<a href="/contact/">' + icon("refresh", 24) + "<div><b>Đổi trả dễ dàng</b><span>Hỗ trợ đổi size trong 7 ngày</span></div></a>" +
    '<a href="/products/">' + icon("leaf", 24) + "<div><b>Chất liệu chọn lọc</b><span>Thoáng nhẹ, thân thiện làn da</span></div></a>" +
    '<a href="/contact/">' + icon("chat", 24) + "<div><b>Tư vấn trực tuyến</b><span>Chat cùng nhân viên Mộc</span></div></a>" +
    "</section>" +
    '<section class="container section"><div class="section-head"><div><span class="eyebrow">TỦ ĐỒ CỦA BẠN</span><h2>Khám phá theo danh mục</h2></div>' +
    link("Tất cả sản phẩm →", "/products/", "text-link") + '</div><div class="shop-category-grid">' + categoryCards +
    '</div></section><section class="soft-section"><div class="container section"><div class="home-tabs-bar">' +
    '<div class="section-head" style="margin-bottom:0"><div><span class="eyebrow">GỢI Ý HÔM NAY</span><h2>Mới tại Mộc</h2></div></div>' +
    '<div class="home-filter-chips" role="tablist" aria-label="Lọc nhanh danh mục">' +
    '<button type="button" class="chip-tab active" data-home-cat="">Tất cả</button>' + tabCats + "</div>" +
    link("Xem tất cả →", "/products/", "text-link") + '</div><div id="home-product-grid">' +
    productGrid(products.items) + "</div></div></section>" +
    (promos.items.length ? '<section class="container section"><div class="section-head"><div><span class="eyebrow">QUÀ TẶNG TỪ MỘC</span><h2>Ưu đãi đang áp dụng</h2></div>' +
      link("Xem tất cả ưu đãi →", "/promotions/", "text-link") + '</div><div class="voucher-grid">' +
      promos.items.map(promoCard).join("") +
      '<div class="shipping-card">' + icon("truck", 30) +
      "<div><h3>Miễn phí giao hàng</h3><p>Tự động miễn phí vận chuyển tiêu chuẩn cho mọi đơn hàng từ 799.000₫.</p></div></div>" +
      "</div></section>" : "") +
    '<section class="container story shop-story" id="story"><div class="story-image">' +
    photo("/static/img/story.jpg", "Không gian phong cách Mộc") +
    '</div><div class="story-copy"><span class="eyebrow">CÂU CHUYỆN CỦA MỘC</span><h2>Ít hơn, vừa đủ cho mình.</h2>' +
    "<p>Mộc chọn những phom dáng giản dị, đường cắt vừa vặn và gam màu đất dễ phối, để bạn luôn cảm thấy tự tin và thoải mái trong từng khoảnh khắc.</p>" +
    link("Tìm món đồ của bạn →", "/products/", "btn primary") + "</div></section>",
  () => {
    const grid = $("#home-product-grid");
    listen("[data-home-cat]", async button => {
      $$("[data-home-cat]").forEach(item => item.classList.toggle("active", item === button));
      const catId = button.dataset.homeCat;
      const result = await get("products", catId ? { limit: 8, danh_muc_id: catId } : { limit: 8 });
      grid.innerHTML = productGrid(result.items);
    });
  });
}

function activeFilterTags(search, categories) {
  const categoryName = categories.find(item => String(item.danh_muc_id) === String(search.danh_muc_id))?.ten_danh_muc;
  const labels = [
    ["q", "Từ khóa: " + search.q],
    ["danh_muc_id", "Danh mục: " + (categoryName || search.danh_muc_id)],
    ["thuong_hieu", "Thương hiệu: " + search.thuong_hieu],
    ["mau_sac", "Màu: " + search.mau_sac],
    ["kich_co", "Cỡ: " + search.kich_co],
    ["gia_min", "Từ: " + money(search.gia_min)],
    ["gia_max", "Đến: " + money(search.gia_max)],
  ].filter(([key]) => Boolean(search[key]));
  if (!labels.length) return "";
  return '<div class="active-filters">' + labels.map(([key, text]) => {
    const next = { ...search };
    delete next[key];
    delete next.offset;
    return '<a class="filter-tag" href="/products/' + queryString(next) + '">' + esc(text) + " ✕</a>";
  }).join("") + link("Xóa tất cả", "/products/", "text-btn") + "</div>";
}

export async function products() {
  const search = params();
  const [page, categories] = await Promise.all([get("products", search), get("categories")]);
  const sort = search.sort || "moi";
  const sortUrl = value => "/products/" + queryString({ ...search, sort: value, offset: "" });
  const quickCategories = '<nav class="catalog-quick-cats" aria-label="Danh mục nhanh">' +
    '<a class="' + (!search.danh_muc_id ? "active" : "") + '" href="/products/">Tất cả</a>' +
    categories.map(category => '<a class="' + (String(search.danh_muc_id) === String(category.danh_muc_id) ? "active" : "") +
      '" href="/products/' + queryString({ danh_muc_id: category.danh_muc_id }) + '">' +
      esc(category.ten_danh_muc) + "</a>").join("") + "</nav>";
  const pricePresets = [
    ["0", "300000", "Dưới 300k"],
    ["300000", "500000", "300k – 500k"],
    ["500000", "800000", "500k – 800k"],
    ["800000", "", "Trên 800k"],
  ];

  return mount('<div class="container shop-page">' +
    '<div class="collection-banner"><div><span class="eyebrow">CỬA HÀNG MỘC FASHION</span>' +
    "<h1>Khám phá sản phẩm</h1><p>Hiện có <strong>" + page.total + "</strong> thiết kế phù hợp với tìm kiếm của bạn.</p></div>" +
    '<span class="collection-illustration">' + icon("leaf", 64) + "</span></div>" +
    quickCategories +
    '<div class="catalog-layout"><aside class="catalog-filter panel is-collapsed" id="catalog-filter">' +
    '<div class="row-between"><h3>' + icon("sliders", 18) + ' Bộ lọc tìm kiếm</h3>' +
    action("Mở / Ẩn", "data-toggle-filter", "text-btn mobile-filter-toggle") + "</div>" +
    '<form method="get" id="catalog-filter-form">' +
    field("Từ khóa / SKU", "q", search.q, "search", 'maxlength="120" placeholder="Ví dụ: sơ mi, linen…"') +
    choice("Danh mục", "danh_muc_id", [["", "Tất cả danh mục"], ...categories.map(x => [x.danh_muc_id, x.ten_danh_muc])], search.danh_muc_id) +
    field("Thương hiệu", "thuong_hieu", search.thuong_hieu, "text", 'maxlength="100" placeholder="Mộc Studio…"') +
    field("Màu sắc", "mau_sac", search.mau_sac, "text", 'maxlength="80" placeholder="Kem, Nâu, Đen…"') +
    '<div class="variant-chip-label" style="margin-top:6px"><span>Kích cỡ nhanh</span></div><div class="filter-chips">' +
    ["S", "M", "L", "XL", "Freesize"].map(sz => '<button type="button" class="filter-chip-btn ' +
      (String(search.kich_co || "").toUpperCase() === sz.toUpperCase() ? "active" : "") +
      '" data-size-preset="' + sz + '">' + sz + "</button>").join("") + "</div>" +
    field("Kích cỡ", "kich_co", search.kich_co, "text", 'maxlength="30"') +
    '<div class="variant-chip-label"><span>Khoảng giá nhanh</span></div><div class="filter-chips">' +
    pricePresets.map(([min, max, labelText]) => '<button type="button" class="filter-chip-btn ' +
      ((search.gia_min || "") === min && (search.gia_max || "") === max ? "active" : "") +
      '" data-price-min="' + min + '" data-price-max="' + max + '">' + labelText + "</button>").join("") + "</div>" +
    '<div class="form-grid">' + field("Giá từ", "gia_min", search.gia_min, "number", 'min="0"') +
    field("Đến giá", "gia_max", search.gia_max, "number", 'min="0"') + "</div>" +
    choice("Sắp xếp", "sort", [["moi", "Mới nhất"], ["gia_tang", "Giá thấp đến cao"], ["gia_giam", "Giá cao đến thấp"]], sort) +
    '<button type="submit" class="btn primary full">Áp dụng bộ lọc</button>' + link("Xóa bộ lọc", "/products/", "reset-link") +
    '</form></aside><div>' +
    '<div class="sort-bar"><div class="sort-pills"><span>Sắp xếp:</span>' +
    '<a class="' + (sort === "moi" ? "active" : "") + '" href="' + esc(sortUrl("moi")) + '">Mới nhất</a>' +
    '<a class="' + (sort === "gia_tang" ? "active" : "") + '" href="' + esc(sortUrl("gia_tang")) + '">Giá thấp → cao</a>' +
    '<a class="' + (sort === "gia_giam" ? "active" : "") + '" href="' + esc(sortUrl("gia_giam")) + '">Giá cao → thấp</a>' +
    '</div><span class="muted-text">Tìm thấy <b>' + page.total + "</b> sản phẩm</span></div>" +
    activeFilterTags(search, categories) +
    productGrid(page.items, "catalog-products") + pager(page) + "</div></div></div>", () => {
    const filterBox = $("#catalog-filter");
    const filterForm = $("#catalog-filter-form");
    listen("[data-toggle-filter]", () => filterBox.classList.toggle("is-collapsed"));
    listen("[data-size-preset]", button => {
      const same = button.classList.contains("active");
      filterForm.elements.kich_co.value = same ? "" : button.dataset.sizePreset;
      $$("[data-size-preset]").forEach(item => item.classList.toggle("active", !same && item === button));
    });
    listen("[data-price-min]", button => {
      const same = button.classList.contains("active");
      filterForm.elements.gia_min.value = same ? "" : button.dataset.priceMin;
      filterForm.elements.gia_max.value = same ? "" : button.dataset.priceMax;
      $$("[data-price-min]").forEach(item => item.classList.toggle("active", !same && item === button));
    });
  });
}

function variantGallery(variant, item) {
  const images = variant.anh.length ? variant.anh : item.anh;
  return '<div class="detail-gallery" id="product-photo">' + selectedPhoto(images[0], variant, item) + "</div>" +
    '<p class="photo-credit" id="photo-credit"' + (images[0]?.mo_ta_anh ? "" : " hidden") + ">" +
    esc(images[0]?.mo_ta_anh) + "</p>" +
    (images.length > 1 ? '<div class="shop-thumbnails">' + images.map((image, index) =>
      '<button type="button" class="shop-thumb' + (index === 0 ? " active" : "") + '" data-gallery="' + index + '" aria-label="Xem ảnh ' + (index + 1) + '">' +
      photo(image.url, "") + "</button>").join("") + "</div>" : "");
}

function selectedPhoto(image, variant, item) {
  return photo(image?.url, [item.ten_san_pham, variant.mau_sac].filter(Boolean).join(" · "), "", true);
}

function variantOffer(variant) {
  return '<div class="prices large"><strong>' + money(variant.gia_ban) + "</strong>" +
    (variant.khuyen_mai ? '<span class="discount">Có ưu đãi</span>' : "") + "</div>" +
    '<p class="sku-label">Mã SKU: <strong>' + esc(variant.sku) + "</strong></p>" +
    '<div class="stock-status' + (variant.kha_dung ? "" : " out") + '">' +
    (variant.kha_dung ? "✓ Còn " + variant.kha_dung + " sản phẩm sẵn sàng giao" : "Biến thể đang hết hàng") + "</div>" +
    (variant.khuyen_mai ? '<div class="product-promo">' + icon("ticket", 22) + "<div><b>" +
      esc(variant.khuyen_mai.ten_chuong_trinh) + "</b><p>" +
      (variant.khuyen_mai.ma_giam_gia ? "Nhập mã " + esc(variant.khuyen_mai.ma_giam_gia) + " ở bước đặt hàng" :
        "Ưu đãi được áp dụng tự động khi đủ điều kiện") + "</p></div></div>" : "");
}

function colorChips(colors, selectedColor) {
  return '<div class="variant-chip-block"><div class="variant-chip-label"><span>Màu sắc</span><strong>' +
    esc(selectedColor) + '</strong></div><div class="variant-chip-group">' +
    colors.map(color => '<label class="variant-chip"><input type="radio" name="mau_sac_chip" value="' + esc(color) + '"' +
      (color === selectedColor ? " checked" : "") + '><span><i class="swatch-dot" style="background:' +
      swatchColor(color) + '"></i>' + esc(color) + "</span></label>").join("") +
    "</div></div>";
}

function sizeChips(sizeOptions, selectedSize) {
  return '<div class="variant-chip-block"><div class="variant-chip-label"><span>Kích cỡ</span><strong>' +
    esc(selectedSize) + '</strong></div><div class="variant-chip-group">' +
    sizeOptions.map(([size, labelText, stock]) => '<label class="variant-chip' + (stock ? "" : " unavailable") +
      '"><input type="radio" name="kich_co_chip" value="' + esc(size) + '"' +
      (size === selectedSize ? " checked" : "") + "><span>" + esc(labelText) + "</span></label>").join("") +
    "</div></div>";
}

function productReviewCard(review) {
  const reviewId = review.danh_gia_id;
  const controls = review.quan_ly_danh_gia ? '<div class="actions">' +
    action("Sửa đánh giá", 'data-product-review="' + reviewId + '" data-review-action="edit"', "text-btn") +
    action("Xóa đánh giá", 'data-product-review="' + reviewId + '" data-review-action="delete"', "text-btn danger-text") +
    "</div>" : "";
  return '<article class="review"><div class="avatar">' + esc(review.nguoi_gui?.[0] || "K") +
    "</div><div><b>" + esc(review.nguoi_gui) + '</b><p class="stars" aria-label="' + review.so_sao +
    ' trên 5 sao">' + "★".repeat(review.so_sao) + "☆".repeat(5 - review.so_sao) + '</p><p class="preserve">' +
    esc(review.noi_dung) + '</p><div class="review-photos">' + review.anh.map(image => photo(image.url, "Ảnh đánh giá")).join("") +
    "</div><small>" + time(review.tao_luc) + "</small>" + controls + "</div></article>";
}

function refreshProductReviews(message, offset) {
  history.replaceState(history.state, "", location.pathname +
    queryString({ ...params(), offset: offset || undefined }) + "#reviews");
  refresh(message);
}

function productReviewForm(account, purchases) {
  if (account && account.vai_tro !== "KHACH_HANG") return "";
  const title = '<section class="panel product-review-form" id="write-review"><h3>Viết đánh giá của bạn</h3>';
  if (!account) return title + link("Đăng nhập để viết đánh giá →",
    loginUrl(location.pathname + location.search + "#write-review"), "text-link") + "</section>";
  if (!purchases.length) return title +
    '<p class="muted-text">Bạn có thể đánh giá sản phẩm đã mua trong đơn hoàn thành và chưa đánh giá.</p></section>';
  return title + '<form id="product-review-form">' +
    choice("Sản phẩm trong đơn mua", "chi_tiet_don_hang_id", purchases.map(line => [
      line.chi_tiet_don_hang_id, line.ma_don_hang + " · " + line.mau_sac + " / " + line.kich_co,
    ])) + reviewFields() + errorBox + primary("Gửi đánh giá") + "</form></section>";
}

export async function product(id, account) {
  const [item, reviews] = await Promise.all([get("products/" + id), get("products/" + id + "/reviews", {
    offset: params().offset, limit: 8,
  })]);
  const variants = item.bien_the;
  let variant = variants.find(v => v.bien_the_san_pham_id === Number(params().bien_the_id)) ||
    variants.find(v => v.kha_dung > 0) || variants[0];
  const sizeItems = color => variants.filter(option => option.mau_sac === color)
    .sort((a, b) => sizeRank(a.kich_co) - sizeRank(b.kich_co) ||
      a.kich_co.localeCompare(b.kich_co, "vi", { numeric: true }))
    .map(option => [option.kich_co, option.kich_co + (option.kha_dung ? "" : " · Hết"), option.kha_dung]);
  const sizeSelectOptions = color => sizeItems(color).map(([sz, , stock]) => [sz, sz + (stock ? "" : " · Hết hàng")]);
  const canBuy = !account || account.vai_tro === "KHACH_HANG";
  const supportUrl = () => "/contact/" + queryString({ bien_the_san_pham_id: variant.bien_the_san_pham_id });

  return mount('<div class="container shop-page"><div class="breadcrumb">' + link("Trang chủ", "/") + "<span>/</span>" +
    link("Sản phẩm", "/products/") + "<span>/</span>" + esc(item.ten_danh_muc) + '</div><section class="product-detail"><div id="variant-gallery">' +
    variantGallery(variant, item) + '</div><div class="detail-copy"><div class="sku-label"><span class="mall-badge">Mộc Studio</span>' +
    esc([item.ten_danh_muc, item.thuong_hieu].filter(Boolean).join(" · ")) + "</div><h1>" + esc(item.ten_san_pham) +
    '</h1><div class="rating">' + (item.so_luot ? '<span>★</span> <strong>' + item.diem_trung_binh + '</strong> <a href="#reviews">(' +
      item.so_luot + " đánh giá)</a>" : '<span class="muted-text">Chưa có đánh giá</span>') + '</div><p class="description preserve">' +
    esc(item.mo_ta) + "</p>" +
    '<form id="add-cart"><div id="variant-options">' +
    '<select name="mau_sac" class="sr-only" aria-label="Màu sắc">' +
    item.mau_sac.map(color => '<option value="' + esc(color) + '"' + (color === variant.mau_sac ? " selected" : "") + ">" + esc(color) + "</option>").join("") +
    "</select>" +
    '<div id="variant-color-chips">' + colorChips(item.mau_sac, variant.mau_sac) + "</div>" +
    '<div id="variant-sizes"><select name="kich_co" class="sr-only" aria-label="Kích cỡ">' +
    sizeSelectOptions(variant.mau_sac).map(([sz, text]) => '<option value="' + esc(sz) + '"' + (sz === variant.kich_co ? " selected" : "") + ">" + esc(text) + "</option>").join("") +
    "</select>" + sizeChips(sizeItems(variant.mau_sac), variant.kich_co) +
    '</div></div><div id="variant-offer" aria-live="polite">' + variantOffer(variant) + "</div>" +
    (canBuy ? '<div class="buy-row"><div class="qty-field-wrap"><span>Số lượng</span><div class="qty-stepper">' +
      '<span role="button" tabindex="0" class="qty-step" data-qty-delta="-1" aria-label="Giảm số lượng">−</span>' +
      '<input type="number" name="quantity" value="1" aria-label="Số lượng" required min="1" max="' + Math.max(1, Math.min(variant.kha_dung, 99)) + '">' +
      '<span role="button" tabindex="0" class="qty-step" data-qty-delta="1" aria-label="Tăng số lượng">+</span>' +
      "</div></div>" +
      primary("Thêm vào giỏ", 'id="variant-buy"' + (variant.kha_dung ? "" : " disabled")) + "</div>" + errorBox : "") +
    '</form>' +
    '<div class="detail-assurances"><div>' + icon("truck", 16) + "<span>Freeship đơn từ 799k</span></div><div>" +
    icon("refresh", 16) + "<span>Đổi size trong 7 ngày</span></div><div>" +
    icon("shield", 16) + "<span>Kiểm tra khi nhận</span></div></div>" +
    '<div class="actions">' + link("Cần tư vấn về sản phẩm này? →", supportUrl(), "text-link variant-contact") + "</div>" +
    '<details open><summary>Thông tin thiết kế &amp; chất liệu</summary><p class="preserve">' +
    esc(variant.mo_ta || item.mo_ta || "Chất liệu thoáng nhẹ, dễ mặc hàng ngày và giữ phom tự nhiên.") +
    "</p></details>" +
    '<details><summary>Hướng dẫn bảo quản</summary><p>Giặt nhẹ ở nhiệt độ dưới 30°C với sản phẩm cùng màu. Tránh phơi trực tiếp dưới nắng gắt để giữ độ bền sợi vải.</p></details>' +
    '</div></section><section class="reviews-section" id="reviews"><h2>Đánh giá sản phẩm</h2>' +
    '<div class="review-overview"><div class="review-score-big"><strong>' +
    (item.so_luot ? esc(item.diem_trung_binh) : "—") + '</strong><span>/ 5 ★</span></div>' +
    '<span class="muted-text">' + (item.so_luot ? item.so_luot + " lượt đánh giá từ khách đã mua" : "Hãy là người đầu tiên chia sẻ cảm nhận") +
    "</span></div>" +
    (reviews.items.length ? reviews.items.map(productReviewCard).join("") : empty("Sản phẩm chưa có đánh giá")) +
    pager(reviews, params()) + productReviewForm(account, reviews.co_the_danh_gia || []) + "</section></div>", () => {
    const form = $("#add-cart");
    bindForm("#product-review-form", async data => {
      const record = reviews.co_the_danh_gia.find(line => String(line.chi_tiet_don_hang_id) === value(data, "chi_tiet_don_hang_id"));
      if (!record) throw new Error("Hãy chọn sản phẩm trong đơn mua.");
      await submitReview(record.don_hang_id, record.chi_tiet_don_hang_id, data);
      refreshProductReviews("Đã gửi đánh giá.", 0);
    });
    listen("[data-product-review]", button => {
      const review = reviews.items.find(entry => entry.danh_gia_id === Number(button.dataset.productReview));
      const { don_hang_id: orderId, chi_tiet_don_hang_id: lineId } = review.quan_ly_danh_gia;
      if (button.dataset.reviewAction === "edit") {
        openReviewDialog(orderId, lineId, review, item.ten_san_pham,
          message => refreshProductReviews(message, reviews.offset));
      } else {
        const offset = reviews.items.length === 1 ? Math.max(0, reviews.offset - reviews.limit) : reviews.offset;
        confirmReviewDeletion(orderId, lineId, message => refreshProductReviews(message, offset));
      }
    });

    function showSelection() {
      $("#variant-gallery").innerHTML = variantGallery(variant, item);
      $("#variant-offer").innerHTML = variantOffer(variant);
      $("#variant-color-chips").innerHTML = colorChips(item.mau_sac, variant.mau_sac);
      if (canBuy) {
        const quantity = form.elements.quantity;
        quantity.max = Math.max(1, Math.min(variant.kha_dung, 99));
        if (Number(quantity.value) > Number(quantity.max)) quantity.value = 1;
        const button = $("#variant-buy");
        button.disabled = !variant.kha_dung;
        button.dataset.unavailable = String(!variant.kha_dung);
      }
      $(".variant-contact").href = supportUrl();
      history.replaceState(history.state, "", location.pathname +
        queryString({ ...params(), bien_the_id: variant.bien_the_san_pham_id }) + location.hash);
    }

    function updateSizesMarkup(color, selectedSize) {
      $("#variant-sizes").innerHTML = '<select name="kich_co" class="sr-only" aria-label="Kích cỡ">' +
        sizeSelectOptions(color).map(([sz, text]) => '<option value="' + esc(sz) + '"' + (sz === selectedSize ? " selected" : "") + ">" + esc(text) + "</option>").join("") +
        "</select>" + sizeChips(sizeItems(color), selectedSize);
    }

    form.addEventListener("change", event => {
      const targetName = event.target.name;
      if (!["mau_sac", "kich_co", "mau_sac_chip", "kich_co_chip"].includes(targetName)) return;
      if (targetName === "mau_sac_chip") form.elements.mau_sac.value = event.target.value;
      if (targetName === "kich_co_chip") form.elements.kich_co.value = event.target.value;

      const color = form.elements.mau_sac.value;
      const size = form.elements.kich_co.value;
      variant = variants.find(option => option.mau_sac === color && option.kich_co === size) ||
        variants.find(option => option.mau_sac === color && option.kha_dung) ||
        variants.find(option => option.mau_sac === color);

      if (targetName === "mau_sac" || targetName === "mau_sac_chip") {
        updateSizesMarkup(color, variant.kich_co);
      } else {
        form.elements.kich_co.value = variant.kich_co;
        const chip = form.querySelector('input[name="kich_co_chip"][value="' + CSS.escape(variant.kich_co) + '"]');
        if (chip) chip.checked = true;
        const sizeLabel = $("#variant-sizes .variant-chip-label strong");
        if (sizeLabel) sizeLabel.textContent = variant.kich_co;
      }
      showSelection();
    });

    function adjustQty(step) {
      if (!canBuy) return;
      const input = form.elements.quantity;
      const max = Number(input.max) || 99;
      const next = Math.min(max, Math.max(1, (Number(input.value) || 1) + Number(step.dataset.qtyDelta)));
      input.value = next;
    }

    form.addEventListener("click", event => {
      const step = event.target.closest("[data-qty-delta]");
      if (step) adjustQty(step);
    });

    form.addEventListener("keydown", event => {
      const step = event.target.closest("[data-qty-delta]");
      if (step && (event.key === "Enter" || event.key === " ")) {
        event.preventDefault();
        adjustQty(step);
      }
    });

    listen("[data-gallery]", button => {
      const images = variant.anh.length ? variant.anh : item.anh;
      const idx = Number(button.dataset.gallery);
      const image = images[idx];
      $("#product-photo").innerHTML = selectedPhoto(image, variant, item);
      $$(".shop-thumb", $("#variant-gallery")).forEach((thumb, i) => thumb.classList.toggle("active", i === idx));
      const credit = $("#photo-credit");
      credit.hidden = !image?.mo_ta_anh;
      credit.textContent = image?.mo_ta_anh || "";
    }, { root: $("#variant-gallery") });

    bindForm(form, async data => {
      if (!canBuy || !variant.kha_dung) throw new Error("Biến thể này chưa thể thêm vào giỏ.");
      const picked = variant;
      const line = { bien_the_san_pham_id: picked.bien_the_san_pham_id, so_luong: Number(data.get("quantity")) };
      if (!account) {
        sessionStorage.setItem("moc-pending-cart", JSON.stringify(line));
        go(loginUrl(location.pathname + queryString({ ...params(), bien_the_id: picked.bien_the_san_pham_id })));
        return;
      }
      const cartData = await post("cart", line);
      const cartCount = $("#cart-count");
      if (cartCount) cartCount.textContent = cartData.items.reduce((sum, entry) => sum + entry.so_luong, 0);
      toast("Đã thêm " + picked.mau_sac + " · " + picked.kich_co + " vào giỏ.");
    });
  });
}

export async function promotions() {
  const page = await get("promotions", params());
  return mount('<div class="container shop-page">' +
    '<div class="collection-banner"><div><span class="eyebrow">MỘC REWARDS &amp; VOUCHER</span>' +
    "<h1>Ưu đãi của Mộc</h1><p>Lưu mã giảm giá hoặc xem các chương trình đang tự động áp dụng trên sản phẩm.</p></div>" +
    '<span class="collection-illustration">' + icon("ticket", 60) + "</span></div>" +
    (page.items.length ? '<div class="voucher-grid promotion-list">' + page.items.map(promoCard).join("") +
      "</div>" + pager(page) : empty("Hiện chưa có ưu đãi")) + "</div>");
}

export async function contact(account) {
  const query = params();
  const logged = account?.vai_tro === "KHACH_HANG";
  if (account && !logged) return mount('<div class="container shop-page">' +
    empty("Tài khoản nội bộ dùng màn hình hỗ trợ", link("Đến khu vực quản lý", "/manage/", "btn secondary")) + "</div>");
  const selectedOrder = logged && /^\d+$/.test(query.don_hang_id || "") ? Number(query.don_hang_id) : null;
  const selectedProduct = /^\d+$/.test(query.bien_the_san_pham_id || "") ? Number(query.bien_the_san_pham_id) : null;
  return mount('<div class="container shop-page">' + heading("Liên hệ Mộc", "Chúng mình luôn sẵn sàng lắng nghe và hỗ trợ bạn.") +
    '<div class="contact-layout"><div class="contact-info"><h2>Mộc có thể giúp gì cho bạn?</h2>' +
    "<p>Gửi câu hỏi về kích cỡ, chất liệu, đơn mua hoặc đổi trả. Mộc dự kiến phản hồi trong vòng 24 giờ.</p>" +
    '<div class="contact-method">' + icon("chat", 22) + "<div><b>Chat trực tiếp</b><span>Bấm nút Tin nhắn ở góc phải bên dưới để trò chuyện ngay</span></div></div>" +
    '<div class="contact-method">' + icon("refresh", 22) + "<div><b>Hỗ trợ đổi trả 7 ngày</b><span>Hoàn toàn thuận tiện khi sản phẩm còn nguyên tem mác</span></div></div>" +
    (logged ? link("Theo dõi các yêu cầu của tôi →", "/account/support/", "text-link") : "") +
    '</div><form class="panel" id="contact-form">' +
    (logged ? "<p class=\"notice\">Phản hồi sẽ gửi đến tài khoản <strong>" + esc(account.email) + "</strong>.</p>" :
      field("Họ và tên", "ho_ten", "", "text", 'required maxlength="150" autocomplete="name"') +
      '<div class="form-grid">' + field("Email", "email_lien_he", "", "email", 'autocomplete="email"') +
      field("Số điện thoại", "so_dien_thoai_lien_he", "", "tel", 'autocomplete="tel"') +
      "</div><p class=\"muted-text\">Vui lòng nhập email hoặc số điện thoại để Mộc có thể phản hồi.</p>") +
    (selectedOrder ? '<p class="notice">Yêu cầu liên quan đơn #' + selectedOrder + ".</p>" : "") +
    (selectedProduct ? '<p class="notice">Yêu cầu liên quan sản phẩm #' + selectedProduct + ".</p>" : "") +
    choice("Loại yêu cầu", "loai", (selectedOrder ? ["TU_VAN", "KHIEU_NAI", "GOP_Y", "HOAN_TIEN"] :
      ["TU_VAN", "KHIEU_NAI", "GOP_Y"]).map(key => [key, label(key)]), query.loai) +
    field("Chủ đề", "chu_de", "", "text", 'required maxlength="200"') +
    area("Nội dung", "noi_dung", "", 'required maxlength="10000"') + errorBox + primary("Gửi yêu cầu") +
    "</form></div></div>", () => bindForm("#contact-form", async (data, form) => {
    const contactPayload = {
      loai: value(data, "loai"), chu_de: value(data, "chu_de"), noi_dung: value(data, "noi_dung"),
      don_hang_id: selectedOrder, bien_the_san_pham_id: selectedProduct,
    };
    if (!logged) {
      contactPayload.ho_ten = value(data, "ho_ten");
      contactPayload.email_lien_he = value(data, "email_lien_he") || null;
      contactPayload.so_dien_thoai_lien_he = value(data, "so_dien_thoai_lien_he") || null;
    }
    const item = await post("support/contact", contactPayload);
    if (logged) go("/account/support/" + item.yeu_cau_ho_tro_id + "/", "Đã gửi yêu cầu hỗ trợ.");
    else form.outerHTML = '<div class="panel"><h2>Đã gửi yêu cầu</h2><p>Mã yêu cầu #' + item.yeu_cau_ho_tro_id +
      ". Mộc dự kiến phản hồi trong " + item.du_kien_phan_hoi_gio + " giờ.</p>" +
      link("Tiếp tục mua sắm", "/products/", "btn primary") + "</div>";
  }));
}

export async function cart() {
  const current = await get("cart");
  const items = current.items;
  if (!items.length) return mount('<div class="container shop-page">' + heading("Giỏ hàng") +
    empty("Giỏ hàng đang trống", link("Khám phá sản phẩm", "/products/", "btn primary")) + "</div>");

  const subtotalSelected = Number(current.tam_tinh_da_chon || 0);
  const shipRemaining = Math.max(0, FREE_SHIP_THRESHOLD - subtotalSelected);
  const shipPercent = Math.min(100, Math.round(subtotalSelected / FREE_SHIP_THRESHOLD * 100));

  return mount('<div class="container shop-page">' + heading("Giỏ hàng", items.length + " dòng sản phẩm trong giỏ") +
    '<div class="cart-layout"><section class="panel basket-panel" aria-label="Sản phẩm trong giỏ">' +
    items.map(line => {
      const id = line.bien_the_san_pham_id;
      return '<article class="basket-line"><input type="checkbox" aria-label="Chọn ' + esc(line.ten_san_pham) +
        '" data-select-line="' + id + '"' + (line.da_chon ? " checked" : "") + (!line.hop_le && !line.da_chon ? " disabled" : "") +
        '><a class="basket-thumbnail" href="' + productPath(line) + '">' + photo(line.anh_url, line.ten_san_pham) + "</a>" +
        '<div class="basket-description"><h3>' + link(line.ten_san_pham, productPath(line)) + "</h3>" +
        '<span class="variant-pill">' + esc(line.mau_sac + " / " + line.kich_co) + "</span>" +
        "<div><small>" + esc(line.sku) + " · " + money(line.gia_ban) + "/chiếc</small></div>" +
        (!line.hop_le ? '<p class="danger-text">SKU đang ngừng bán hoặc số lượng đã vượt tồn.</p>' : "") +
        '</div><form class="basket-qty" data-quantity="' + id + '">' +
        '<div class="qty-stepper"><span role="button" tabindex="0" class="qty-step" data-cart-step="-1" aria-label="Giảm">−</span>' +
        '<input type="number" name="quantity" value="' + line.so_luong + '" required min="1" max="99" aria-label="Số lượng">' +
        '<span role="button" tabindex="0" class="qty-step" data-cart-step="1" aria-label="Tăng">+</span></div>' +
        '<button type="submit" class="text-btn">Cập nhật</button>' + errorBox + '</form><div class="basket-price"><strong>' +
        money(line.tam_tinh) + "</strong>" + action("Xóa", 'data-remove-line="' + id + '"', "text-btn danger-text") + "</div></article>";
    }).join("") + '</section><aside class="panel order-summary"><h2>Tóm tắt đơn hàng</h2>' +
    '<div class="ship-progress">' + (shipRemaining === 0 ?
      "🎉 Đơn hàng của bạn đã đủ điều kiện <strong>Miễn phí vận chuyển tiêu chuẩn</strong>!" :
      "Mua thêm <strong>" + money(shipRemaining) + "</strong> để được <strong>Miễn phí vận chuyển</strong>") +
    '<div class="ship-progress-track"><div class="ship-progress-fill" style="width:' + shipPercent + '%"></div></div></div>' +
    '<div class="shop-totals"><span>Tạm tính đã chọn</span><b>' +
    money(current.tam_tinh_da_chon) + "</b></div><p class=\"muted-text\">Phí vận chuyển và mã giảm giá được tính chính xác ở bước đặt hàng.</p>" +
    (items.some(line => line.da_chon && line.hop_le) ? link("Tiến hành đặt hàng →", "/checkout/", "btn primary full") : "") +
    link("← Tiếp tục mua sắm", "/products/", "text-link") + "</aside></div></div>", () => {
    listen("[data-select-line]", async box => {
      await patch("cart/" + box.dataset.selectLine, { da_chon: box.checked });
      refresh();
    }, { type: "change" });
    document.querySelectorAll("[data-quantity]").forEach(form => {
      bindForm(form, async data => {
        await patch("cart/" + form.dataset.quantity, { so_luong: Number(data.get("quantity")) });
        refresh("Đã cập nhật số lượng.");
      });
      const stepAdjust = step => {
        const input = form.elements.quantity;
        const next = Math.min(99, Math.max(1, (Number(input.value) || 1) + Number(step.dataset.cartStep)));
        if (next !== Number(input.value)) {
          input.value = next;
          form.requestSubmit();
        }
      };
      form.addEventListener("click", event => {
        const step = event.target.closest("[data-cart-step]");
        if (step) stepAdjust(step);
      });
      form.addEventListener("keydown", event => {
        const step = event.target.closest("[data-cart-step]");
        if (step && (event.key === "Enter" || event.key === " ")) {
          event.preventDefault();
          stepAdjust(step);
        }
      });
    });
    listen("[data-remove-line]", button => confirm("Xóa khỏi giỏ?", "Bạn có thể thêm lại sản phẩm từ trang cửa hàng.", async () => {
      await remove("cart/" + button.dataset.removeLine);
      refresh("Đã xóa sản phẩm khỏi giỏ.");
    }, "Xóa sản phẩm"));
  });
}

export const addressFields = (profile = {}) => '<div class="form-grid">' +
  field("Người nhận", "ho_ten", profile.ho_ten, "text", 'required maxlength="150" autocomplete="name"') +
  field("Số điện thoại nhận hàng", "so_dien_thoai_lien_he", profile.so_dien_thoai_lien_he, "tel",
    'required maxlength="20" autocomplete="tel"') + "</div>" +
  area("Địa chỉ nhận hàng", "dia_chi", profile.dia_chi, 'required maxlength="500" autocomplete="street-address"') +
  field("Email liên hệ (tùy chọn)", "email_lien_he", profile.email_lien_he, "email", 'maxlength="254" autocomplete="email"');

export const addressPayload = data => ({
  ho_ten: value(data, "ho_ten"), so_dien_thoai_lien_he: value(data, "so_dien_thoai_lien_he"),
  dia_chi: value(data, "dia_chi"), email_lien_he: value(data, "email_lien_he") || null,
});

export function profileContact(account) {
  return {
    ho_ten: account?.ho_so?.ho_ten, dia_chi: account?.ho_so?.dia_chi,
    so_dien_thoai_lien_he: account?.so_dien_thoai, email_lien_he: account?.email,
  };
}

function checkoutOptions(data) {
  return {
    kenh_thanh_toan: value(data, "kenh_thanh_toan"),
    phuong_thuc_van_chuyen: value(data, "phuong_thuc_van_chuyen"),
    ma_giam_gia: value(data, "ma_giam_gia") || null,
  };
}

function quoteView(quote, names) {
  return '<h2>Báo giá đã xác nhận</h2><ul class="quote-items">' + quote.items.map(line =>
    "<li><span>" + esc(names.get(line.bien_the_san_pham_id) || line.bien_the_san_pham_id) + " × " + line.so_luong + "</span><b>" +
    money(Number(line.don_gia_ban_dau) * line.so_luong - Number(line.tien_giam)) + "</b></li>").join("") +
    '</ul><div class="shop-totals"><span>Tạm tính</span><b>' + money(quote.tam_tinh) +
    "</b><span>Giảm giá</span><b>−" + money(quote.tien_giam) + "</b><span>Phí vận chuyển</span><b>" +
    money(quote.phi_van_chuyen) + '</b></div><div class="shop-totals total"><span>Tổng thanh toán</span><strong>' +
    money(quote.tong_tien) + "</strong></div>";
}

export async function checkout(account) {
  const [basket, addresses, methods] = await Promise.all([get("cart"), get("me/addresses"), get("payment-methods")]);
  const selected = basket.items.filter(line => line.da_chon);
  if (!selected.length) return mount('<div class="container shop-page">' +
    empty("Hãy chọn sản phẩm trong giỏ hàng", link("Về giỏ hàng", "/cart/", "btn primary")) + "</div>");
  const names = new Map(selected.map(line => [line.bien_the_san_pham_id, line.ten_san_pham + " · " + line.mau_sac + " / " + line.kich_co]));
  const allowOnline = methods.some(method => method.co_the_bat_dau !== false);
  const ways = allowOnline ? [["COD", label("COD")], ["TRUC_TUYEN", label("TRUC_TUYEN")]] : [["COD", label("COD")]];
  const previewList = selected.map(line =>
    '<div class="mini-product">' + photo(line.anh_url, line.ten_san_pham) + "<div><b>" + esc(line.ten_san_pham) +
    "</b><small>" + esc(line.mau_sac + " / " + line.kich_co) + " × " + line.so_luong + "</small></div><strong>" +
    money(line.tam_tinh) + "</strong></div>").join("");

  return mount('<div class="container shop-page">' +
    '<div class="checkout-steps"><span class="done">01 Giỏ hàng</span><i></i><span class="active">02 Giao hàng &amp; thanh toán</span><i></i><span>03 Hoàn tất</span></div>' +
    heading("Đặt hàng", "Xác nhận địa chỉ, vận chuyển và báo giá trước khi tạo đơn.") +
    '<form id="checkout-form" class="checkout-layout"><section><div class="panel"><h2>1. Địa chỉ &amp; Vận chuyển</h2>' +
    choice("Địa chỉ giao hàng", "address", [...addresses.map(a => [a.thong_tin_ca_nhan_id, a.ho_ten + " · " + a.dia_chi]),
      ["new", "Dùng thông tin hồ sơ hoặc nhập địa chỉ mới"]],
    addresses[0]?.thong_tin_ca_nhan_id || "new") +
    '<fieldset id="new-address" ' + (addresses.length ? "hidden disabled" : "") + ">" +
    addressFields(profileContact(account)) + checkoutLocationFields + "</fieldset>" +
    '<div class="variant-chip-label"><span>Phương thức vận chuyển</span></div>' +
    '<select name="phuong_thuc_van_chuyen" class="sr-only" aria-label="Vận chuyển"><option value="TIEU_CHUAN" selected>Tiêu chuẩn</option><option value="NHANH">Giao nhanh</option></select>' +
    '<div class="choice-grid">' +
    '<button type="button" class="choice-card active" data-ship-choice="TIEU_CHUAN">' + icon("truck", 18) +
    "<div><strong>Giao tiêu chuẩn</strong><small>30.000₫ · Miễn phí đơn từ 799k</small></div></button>" +
    '<button type="button" class="choice-card" data-ship-choice="NHANH">' + icon("sparkles", 18) +
    "<div><strong>Giao nhanh</strong><small>50.000₫ · Ưu tiên xử lý</small></div></button></div>" +
    area("Ghi chú giao hàng (tùy chọn)", "ghi_chu", "", 'maxlength="1000" placeholder="Ví dụ: Giao giờ hành chính, gọi trước khi tới…"') +
    '</div><div class="panel"><h2>2. Thanh toán &amp; Mã ưu đãi</h2>' +
    '<select name="kenh_thanh_toan" class="sr-only" aria-label="Phương thức thanh toán">' +
    ways.map(([val, text]) => '<option value="' + esc(val) + '">' + esc(text) + "</option>").join("") + "</select>" +
    '<div class="choice-grid">' +
    ways.map(([val, text], idx) => '<button type="button" class="choice-card' + (idx === 0 ? " active" : "") +
      '" data-channel-choice="' + esc(val) + '">' + icon(val === "COD" ? "bag" : "shield", 18) +
      "<div><strong>" + esc(text) + "</strong><small>" +
      (val === "COD" ? "Trả tiền mặt khi nhận hàng" : "MoMo, VNPAY, ZaloPay, ShopeePay…") + "</small></div></button>").join("") +
    "</div>" +
    (methods.length ? paymentChoices(methods, { hidden: true }) : "") +
    field("Mã giảm giá (tùy chọn)", "ma_giam_gia", "", "text", 'maxlength="50" placeholder="Nhập mã ưu đãi nếu có"') + "</div></section>" +
    '<aside class="panel order-summary"><div id="quote-result" aria-live="polite"><h2>Đơn hàng của bạn (' + selected.length + ")</h2>" +
    previewList + '<p class="help">Bước 1: Bấm <b>Xem báo giá</b> để kiểm tra tồn kho và phí giao hàng.<br>Bước 2: Bấm <b>Xác nhận đặt hàng</b>.</p></div>' +
    errorBox + '<div class="checkout-actions">' + primary("Xem báo giá", 'value="quote" id="quote-button"') +
    '<button type="submit" id="place-order" class="btn primary full" value="place" data-unavailable="true" disabled>Xác nhận đặt hàng</button></div>' +
    link("← Quay lại giỏ hàng", "/cart/", "text-link") + "</aside></form></div>", () => {
    const form = $("#checkout-form");
    const place = $("#place-order");
    const formatDeliveryAddress = bindCheckoutLocation(form);
    let quote = null;
    let quoteInputs = "";
    const invalidate = () => {
      quote = null;
      place.disabled = true;
      place.dataset.unavailable = "true";
      $("#quote-result").innerHTML = "<h2>Đơn hàng của bạn (" + selected.length + ")</h2>" + previewList +
        '<p class="help">Bấm <b>Xem báo giá</b> để cập nhật số tiền phải trả.</p>';
    };
    form.addEventListener("input", event => {
      if (["kenh_thanh_toan", "ma_giam_gia", "phuong_thuc_van_chuyen"].includes(event.target.name)) invalidate();
    });
    const providers = $("[data-payment-options]", form);
    const syncChannelUI = () => {
      const currentChannel = form.elements.kenh_thanh_toan.value;
      $$("[data-channel-choice]", form).forEach(btn => btn.classList.toggle("active", btn.dataset.channelChoice === currentChannel));
      if (providers) {
        const online = currentChannel === "TRUC_TUYEN";
        providers.hidden = providers.disabled = !online;
      }
    };
    const syncShipUI = () => {
      const currentShip = form.elements.phuong_thuc_van_chuyen.value;
      $$("[data-ship-choice]", form).forEach(btn => btn.classList.toggle("active", btn.dataset.shipChoice === currentShip));
    };
    form.elements.kenh_thanh_toan.addEventListener("change", () => {
      syncChannelUI();
      invalidate();
    });
    form.elements.phuong_thuc_van_chuyen.addEventListener("change", () => {
      syncShipUI();
      invalidate();
    });
    syncChannelUI();
    syncShipUI();
    window.addEventListener("pageshow", syncChannelUI);

    listen("[data-ship-choice]", button => {
      form.elements.phuong_thuc_van_chuyen.value = button.dataset.shipChoice;
      form.elements.phuong_thuc_van_chuyen.dispatchEvent(new Event("change", { bubbles: true }));
    }, { root: form });

    listen("[data-channel-choice]", button => {
      form.elements.kenh_thanh_toan.value = button.dataset.channelChoice;
      form.elements.kenh_thanh_toan.dispatchEvent(new Event("change", { bubbles: true }));
    }, { root: form });

    form.elements.address.addEventListener("change", () => {
      const manual = form.elements.address.value === "new";
      $("#new-address").hidden = !manual;
      $("#new-address").disabled = !manual;
    });
    $("#quote-button").formNoValidate = true;
    bindForm(form, async (data, _, event) => {
      const options = checkoutOptions(data);
      const key = JSON.stringify(options);
      if (event.submitter?.value !== "place") {
        const result = await post("checkout/quote", options);
        if (JSON.stringify(checkoutOptions(new FormData(form))) !== key) return;
        quote = result;
        quoteInputs = key;
        $("#quote-result").innerHTML = quoteView(quote, names);
        delete place.dataset.unavailable;
        place.disabled = false;
        return;
      }
      if (!quote || key !== quoteInputs) {
        invalidate();
        throw new Error("Hãy lấy và kiểm tra báo giá mới trước khi đặt hàng.");
      }
      const provider = value(data, "nha_cung_cap");
      if (options.kenh_thanh_toan === "TRUC_TUYEN" &&
          !methods.some(item => item.nha_cung_cap === provider && item.co_the_bat_dau !== false)) {
        throw new Error("Hãy chọn cổng thanh toán.");
      }
      const address = value(data, "address");
      const delivery = address === "new" ? addressPayload(data) : null;
      if (delivery) delivery.dia_chi = formatDeliveryAddress(delivery.dia_chi);
      const orderData = {
        ...options, xac_nhan_gia: quote.xac_nhan_gia, ghi_chu: value(data, "ghi_chu") || null,
        ...(delivery ? { giao_nhan: delivery } : { thong_tin_ca_nhan_id: Number(address) }),
      };
      let order;
      try {
        order = await post("checkout", orderData);
      } catch (error) {
        if (error.status === 409) invalidate();
        throw error;
      }
      if (order.kenh_thanh_toan === "COD") {
        go("/order-success/" + order.don_hang_id + "/");
        return;
      }
      const path = "/payment/" + order.don_hang_id + "/" + queryString({ provider });
      if (provider === "DEMO_WALLET") {
        go(path);
        return;
      }
      try {
        const payment = await createPayment(order.don_hang_id, provider);
        const url = safeUrl(payment.checkout_url);
        go(url || path);
      } catch (error) {
        // Đơn đã được tạo. Mở trang thanh toán để thử lại giao dịch trên cùng đơn.
        go(path, error.message);
      }
    });
  });
}

const paymentPending = new Set(["KHOI_TAO", "CHO_KET_QUA", "DANG_DOI_SOAT"]);
const orderUrl = id => "/account/orders/" + id + "/";

async function createPayment(id, provider) {
  const storageKey = "moc-payment-key-" + id;
  let attempt = JSON.parse(sessionStorage.getItem(storageKey) || "null");
  if (!attempt || attempt.provider !== provider) {
    attempt = { provider, key: crypto.randomUUID() };
    sessionStorage.setItem(storageKey, JSON.stringify(attempt));
  }
  try {
    const result = await post("orders/" + id + "/payments", { nha_cung_cap: provider, khoa_chong_trung: attempt.key });
    sessionStorage.removeItem(storageKey);
    return result;
  } catch (error) {
    if (error.code === "hosted_checkout_unavailable") sessionStorage.removeItem(storageKey);
    throw error;
  }
}

function paymentResultText(item) {
  if (item.trang_thai === "THANH_CONG") return "Đã xác minh thanh toán.";
  if (item.khach_huy) return "Bạn đã hủy thanh toán tại cổng.";
  if (item.trang_thai === "THAT_BAI") return "Giao dịch thanh toán thất bại.";
  if (item.trang_thai === "HET_HAN") return "Giao dịch thanh toán đã hết hạn.";
  if (item.da_thoat_zalopay) return "Đang xác nhận hủy tại ZaloPay. Bạn có thể bấm Đối soát để kiểm tra lại.";
  return "Đang kiểm tra kết quả từ cổng thanh toán.";
}

function paymentRows(items, canPay, methods) {
  return items.length ? '<div class="payment-list">' + items.map(item =>
    '<article class="payment-line"><div><strong>' + esc(label(item.nha_cung_cap || item.phuong_thuc)) +
    "</strong><small>" + money(item.so_tien) + " · " + time(item.tao_luc) + "</small></div><div>" +
    badge(item.trang_thai, item.khach_huy ? "Khách hủy thanh toán" : item.da_thoat_zalopay ?
      "Đang xác nhận hủy" : undefined) + '</div><div class="actions">' +
    (canPay && !item.da_thoat_zalopay && safeUrl(item.checkout_url) ? '<a class="btn primary" href="' +
      esc(safeUrl(item.checkout_url)) + '" referrerpolicy="no-referrer">' +
      (isSimulatedPayment(item.nha_cung_cap) ? "Mở trang mô phỏng" : "Mở cổng thanh toán") + "</a>" : "") +
    (item.co_the_doi_soat ?
      action("Đối soát", 'data-reconcile="' + item.thanh_toan_id + '"') : "") +
    (canPay && paymentPending.has(item.trang_thai) && isSimulatedPayment(item.nha_cung_cap) &&
      methods.some(method => method.nha_cung_cap === item.nha_cung_cap) ?
      action("Đổi cổng thanh toán", 'data-change-demo="' + item.thanh_toan_id + '"') : "") + "</div>" +
    "</article>").join("") + "</div>" :
    '<p class="muted-text">Đơn chưa có giao dịch thanh toán.</p>';
}

export async function payment(id) {
  const query = params();
  const { gateway_return: returned, payment_id: returnedId, provider: preferred } = query;
  const fromGateway = returned === "1";
  // Backend kiểm tra checksum của ZaloPay và đối soát riêng với cổng.
  const zaloReturn = fromGateway && query.apptransid && query.checksum ? Object.fromEntries(
    ["appid", "apptransid", "pmcid", "bankcode", "amount", "discountamount", "status", "checksum"]
      .map(key => [key, query[key]]),
  ) : null;
  if (fromGateway) history.replaceState(history.state, "", location.pathname);
  const [order, methods, payments] = await Promise.all([get("orders/" + id), get("payment-methods"), get("orders/" + id + "/payments")]);
  const canPay = order.trang_thai_don_hang_id === "CHO_THANH_TOAN" && new Date(order.het_han_giu_hang_luc) > new Date();
  const pending = payments.some(item => paymentPending.has(item.trang_thai));
  const attempts = zaloReturn ? payments.filter(item => item.nha_cung_cap === "ZALOPAY") : payments;
  const returnedPayment = fromGateway ? (returnedId ?
    attempts.find(item => String(item.thanh_toan_id) === returnedId) :
    attempts.find(item => item.co_the_doi_soat) || attempts[0]) :
    payments.find(item => canPay && item.da_thoat_zalopay && item.co_the_doi_soat);
  return mount('<div class="container shop-page payment-page-live">' + heading("Thanh toán đơn " + order.ma_don_hang) +
    '<div class="panel row-between"><div><small>Số tiền cần thanh toán</small><div class="payment-total">' + money(order.tong_tien) + "</div></div>" +
    badge(order.trang_thai_don_hang_id) + '</div><div class="panel"><h2>Giao dịch</h2><div id="payment-attempts">' +
    paymentRows(payments, canPay, methods) + '</div><div class="actions">' + action("Làm mới trạng thái", "data-payment-refresh") +
    link("Xem đơn mua →", orderUrl(id), "text-link") + "</div></div>" +
    (returnedPayment ? '<p class="notice" role="status" id="gateway-return-status">' +
      esc(paymentResultText(returnedPayment)) + "</p>" : "") +
    (canPay && !pending ? '<form class="panel" id="payment-form">' + paymentChoices(methods, { selected: preferred }) +
      errorBox + (methods.some(method => method.co_the_bat_dau !== false) ? primary("Tạo giao dịch thanh toán") : "") + "</form>" : "") +
    (canPay ? '<p class="muted-text">Giữ hàng đến ' + time(order.het_han_giu_hang_luc) + ".</p>" : "") + "</div>", () => {
    bindForm("#payment-form", async data => {
      const provider = value(data, "nha_cung_cap");
      const result = await createPayment(id, provider);
      const url = safeUrl(result.checkout_url);
      if (url) go(url);
      else refresh("Đã ghi nhận giao dịch. Hãy kiểm tra trạng thái.");
    });
    listen("[data-payment-refresh]", () => refresh());
    listen("[data-change-demo]", async button => {
      await post("payments/demo/" + button.dataset.changeDemo, { ket_qua: "THAT_BAI" });
      history.replaceState(history.state, "", location.pathname);
      refresh("Bạn có thể chọn cổng thanh toán khác.");
    });
    listen("[data-reconcile]", async button => {
      const result = await post("payments/" + button.dataset.reconcile);
      refresh(paymentResultText(result));
    });
    if (returnedPayment?.co_the_doi_soat) {
      async function confirmReturn(retry) {
        try {
          const result = await post("payments/" + returnedPayment.thanh_toan_id, zaloReturn ? { zalopay_return: zaloReturn } : {});
          if (!paymentPending.has(result.trang_thai) || (result.da_thoat_zalopay && !returnedPayment.da_thoat_zalopay)) {
            refresh(paymentResultText(result));
          } else if (retry) {
            window.setTimeout(() => confirmReturn(false), 6000);
          }
        } catch {
          $("#gateway-return-status").textContent = "Đang chờ xác nhận. Bạn có thể bấm Đối soát để tra cứu lại.";
        }
      }
      confirmReturn(true);
    }
    if (pending) {
      const timer = setInterval(async () => {
        if (document.hidden) return;
        try {
          const result = await get("orders/" + id + "/payments");
          if (JSON.stringify(result) !== JSON.stringify(payments)) refresh();
        } catch { /* The manual refresh button remains available. */ }
      }, 8000);
      window.addEventListener("pagehide", () => clearInterval(timer), { once: true });
    }
  });
}

export async function success(id) {
  const order = await get("orders/" + id);
  return mount('<div class="container shop-page success-page"><div class="success-mark" aria-hidden="true">✓</div>' +
    '<span class="eyebrow">CẢM ƠN BẠN ĐÃ CHỌN MỘC</span>' +
    heading("Đã ghi nhận đơn hàng", "Mã đơn " + order.ma_don_hang) +
    '<div class="panel success-info"><div><span>Mã đơn</span><b>' + esc(order.ma_don_hang) +
    "</b></div><div><span>Tổng tiền</span><b>" + money(order.tong_tien) +
    "</b></div><div><span>Trạng thái</span>" + badge(order.trang_thai_don_hang_id) + '</div></div><div class="actions center">' +
    link("Theo dõi đơn mua", orderUrl(id), "btn primary") + link("Tiếp tục mua sắm", "/products/", "btn secondary") + "</div></div>");
}
