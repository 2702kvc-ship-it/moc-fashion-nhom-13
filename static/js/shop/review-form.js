import { patch, post, remove, uploadImage } from "./api.js";
import { area, bindForm, choice, confirm, dialog, errorBox, esc, imageInput, photo, primary, value } from "./ui.js";

const reviewPath = (orderId, lineId) => "orders/" + orderId + "/lines/" + lineId + "/review";

export function reviewFields(review) {
  return choice("Điểm đánh giá", "so_sao", [5, 4, 3, 2, 1].map(score => [score, score + " sao"]), review?.so_sao || 5) +
    area("Nhận xét", "noi_dung", review?.noi_dung, 'required maxlength="2000"') +
    (review?.anh?.length ? '<div class="review-photos">' +
      review.anh.map(image => photo(image.url, "Ảnh đã tải")).join("") + "</div>" : "") +
    imageInput(review?.anh?.length ? "Tải ảnh thay thế (tối đa 5 ảnh)" : "Thêm ảnh (tối đa 5 ảnh)", "photos", true);
}

export async function submitReview(orderId, lineId, data, editing = false) {
  const files = data.getAll("photos").filter(file => file.size);
  if (files.length > 5) throw new Error("Chỉ chọn tối đa 5 ảnh.");
  const body = { so_sao: Number(data.get("so_sao")), noi_dung: value(data, "noi_dung") };
  if (files.length) body.anh = (await Promise.all(files.map(uploadImage))).map(url => ({ url }));
  return (editing ? patch : post)(reviewPath(orderId, lineId), body);
}

export function openReviewDialog(orderId, lineId, review, productName, onSave) {
  dialog(review ? "Sửa đánh giá" : "Đánh giá sản phẩm",
    '<form id="review-form"><p>' + esc(productName) + "</p>" +
    reviewFields(review) + errorBox + '<div class="actions end">' + primary("Lưu đánh giá") + "</div></form>", () =>
    bindForm("#review-form", async data => {
      await submitReview(orderId, lineId, data, Boolean(review));
      onSave("Đã lưu đánh giá.");
    }));
}

export function confirmReviewDeletion(orderId, lineId, onDelete) {
  confirm("Xóa đánh giá?", "Đánh giá sẽ được gỡ khỏi trang sản phẩm.", async () => {
    await remove(reviewPath(orderId, lineId));
    onDelete("Đã xóa đánh giá.");
  }, "Xóa đánh giá");
}
