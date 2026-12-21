from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

from .errors import Problem

MAX_FILE = 5 * 1024 * 1024
MAX_PIXELS = 16_000_000


def check_upload_length(length):
    if length.isdecimal() and (len(length) > 10 or int(length) > MAX_FILE + 65536):
        raise Problem("invalid_image_size", "Hãy chọn một tệp ảnh tối đa 5 MB.", 413)


def jpeg_bytes(upload, *, max_side=2000):
    if not upload or upload.size > MAX_FILE:
        raise Problem("invalid_image_size", "Hãy chọn một tệp ảnh tối đa 5 MB.", 413)
    try:
        with Image.open(upload) as image:
            if image.format not in {"JPEG", "PNG", "WEBP"} or image.width * image.height > MAX_PIXELS:
                raise Problem("invalid_image", "Ảnh phải là JPEG, PNG hoặc WebP và tối đa 16 megapixel.")
            # Giải mã ảnh và lưu lại dưới dạng JPEG để bỏ metadata của tệp tải lên.
            clean = ImageOps.exif_transpose(image).convert("RGB")
            clean.thumbnail((max_side, max_side))
            output = BytesIO()
            clean.save(output, format="JPEG", quality=88)
            return output.getvalue()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise Problem("invalid_image", "Không đọc được ảnh tải lên.") from exc
