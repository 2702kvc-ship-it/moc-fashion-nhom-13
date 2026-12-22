import { choice } from "./ui.js";

// Nạp danh mục cùng máy chủ khi mở checkout để các ô chọn dùng được cả khi demo local.
const catalogUrl = new URL("../../data/vietnam-delivery-locations.json?v=1", import.meta.url);
let catalogRequest;

function loadCatalog() {
  catalogRequest ??= fetch(catalogUrl).then(async response => {
    if (!response.ok) throw new Error("Không tải được danh mục địa chỉ.");
    const { provinces } = await response.json();
    return new Map(provinces.map(province => [province.code, province]));
  }).catch(error => {
    catalogRequest = undefined;
    throw error;
  });
  return catalogRequest;
}

export const checkoutLocationFields = '<div class="form-grid">' +
  choice("Tỉnh/Thành phố nhận hàng", "delivery_province", [["", "Chọn tỉnh/thành phố"]], "",
    'disabled aria-describedby="checkout-location-help"') +
  choice("Phường/Xã nhận hàng", "delivery_ward", [["", "Chọn tỉnh/thành phố trước"]], "", "disabled") +
  '</div><p class="help" id="checkout-location-help" aria-live="polite">' +
  'Nếu đã nhập địa chỉ đầy đủ ở ô bên trên, bạn có thể bỏ trống hai ô này.</p>';

const locationName = name => (name ?? "").trim().toLocaleLowerCase("vi")
  .replace(/^(?:tỉnh|thành phố|phường|xã|đặc khu)\s+/u, "");

function withLocation(detail, ward, province) {
  if (!detail.trim() || !ward || !province) return detail;

  // Gộp vào dia_chi hiện có để đơn hàng và sổ giao nhận cũ vẫn dùng chung một định dạng.
  // Nếu địa chỉ điền tay đã kết thúc bằng đúng phường/xã và tỉnh/thành phố, chỉ lưu một lần.
  const parts = detail.split(",").map(part => part.trim()).filter(Boolean);
  if (locationName(parts.at(-1)) === locationName(province)) parts.pop();
  if (locationName(parts.at(-1)) === locationName(ward)) parts.pop();
  const fullAddress = [...parts, ward, province].join(", ");
  if (fullAddress.length > 500) {
    throw new Error("Địa chỉ đầy đủ không được dài quá 500 ký tự. Vui lòng rút gọn ô địa chỉ.");
  }
  return fullAddress;
}

export function bindCheckoutLocation(form) {
  const province = form.elements.delivery_province;
  const ward = form.elements.delivery_ward;
  const help = form.querySelector("#checkout-location-help");
  const vietnamese = new Intl.Collator("vi");
  let provinces = new Map();

  province.addEventListener("change", () => {
    // Đổi cấp tỉnh phải bỏ lựa chọn cũ, kể cả khi hai nơi có phường/xã trùng tên.
    const locations = provinces.get(province.value)?.wards;
    ward.replaceChildren(new Option(locations ? "Chọn phường/xã" : "Chọn tỉnh/thành phố trước", ""));
    if (locations) {
      const sorted = [...locations].sort((left, right) => vietnamese.compare(locationName(left[1]), locationName(right[1])));
      ward.append(...sorted.map(([code, name]) => new Option(name, code)));
    }
    ward.disabled = !locations;
    ward.required = Boolean(locations);
  });

  loadCatalog().then(catalog => {
    provinces = catalog;
    const sorted = [...catalog.values()].sort((left, right) => vietnamese.compare(locationName(left.name), locationName(right.name)));
    province.append(...sorted.map(unit => new Option(unit.name, unit.code)));
    province.disabled = false;
  }).catch(() => {
    help.textContent = "Hiện chưa tải được danh mục. Bạn vẫn có thể nhập địa chỉ đầy đủ vào ô bên trên.";
  });

  return detail => withLocation(detail, ward.selectedOptions[0]?.value && ward.selectedOptions[0].text,
    provinces.get(province.value)?.name);
}
