# Kiểm tra bản mẫu

## Đã thực hiện

- Django system check: không có lỗi cấu hình.
- checks/check_routes.py: 31 URL trả về 200, các tệp local đầy đủ, URL không tồn tại trả về 404.
- Kiểm tra cú pháp cả 5 tệp JavaScript bằng Node VM.
- Bộ checks/prototype-check.mjs: **18 nhóm kiểm tra qua**:
  - Dựng 10 trang công khai, 11 trang riêng khách hàng, 16 màn hình quản lý theo vai trò.
  - Sai/đúng đăng nhập; đăng ký chờ xác nhận, OTP sai/đúng.
  - Thêm giỏ; mã hợp lệ/không tồn tại/hết hạn.
  - COD tạo Chờ xác nhận, trừ tồn và xóa giỏ.
  - Yêu cầu hủy không hủy ngay; Nhân viên duyệt mới trả tồn.
  - Đối soát không ghi nhận trả tiền; tra cứu cùng giao dịch; đúng kết quả mới chuyển Chờ xác nhận; không xử lý lặp.
  - Phân quyền Nhân viên; không xuất quá tồn; hết hàng khóa nút mua; không tự khóa Admin.
- Quan sát Chrome: trang chủ, đăng nhập Khách hàng, chi tiết sản phẩm, đăng nhập Quản lý và dashboard trong cửa sổ hẹp/rộng.
- Có CSS responsive ở 1200, 900, 600 px; chưa hoàn tất kiểm thử trên thiết bị di động thật.

## Cách hiểu kết quả

Node VM kiểm tra logic và hàm dựng màn hình với DOM tối thiểu; không thay thế kiểm thử end-to-end toàn bộ. Kết nối điều khiển Chrome có lúc ngắt nên quan sát UI tập trung ở trang đại diện; không khẳng định đã nhấn mọi nút của mọi UC.

Lỗi server/network thật, cổng thanh toán, nhiều người dùng đồng thời và bảo mật production nằm ngoài phạm vi frontend.

Các bộ kiểm tra không sửa localStorage trong trình duyệt. Kiểm tra URL và tệp cục bộ bằng python checks/check_routes.py.
