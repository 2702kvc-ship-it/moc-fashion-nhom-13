# Đối chiếu Use Case — màn hình

Mã dưới đây lấy theo **đặc tả chi tiết**, đồng nhất với sơ đồ được gửi kèm. Bảng danh mục văn bản có đánh số lệch. Quên mật khẩu trong bảng danh mục ghi UC03 nhưng sơ đồ không có nút riêng; bản mẫu xem đây là luồng mở rộng UC02.

| UC | Tên theo đặc tả | Vai trò | Trang / màn hình | Tương tác và ràng buộc minh họa |
|---|---|---|---|---|
| UC01 | Đăng ký | Khách vãng lai | /register/ → /verify/ → /login/ | Họ tên, email, SĐT, mật khẩu/xác nhận; trùng thông tin, mật khẩu mạnh; Chờ xác nhận; OTP sai/hết hạn/gửi lại; đúng OTP mới kích hoạt |
| UC02 | Đăng nhập | Tất cả tài khoản | /login/ | Email/SĐT; sai, khóa; 5 lần sai chờ 60 giây; điều hướng vai trò; tiếp tục thêm giỏ sau đăng nhập |
| Mở rộng UC02 | Quên mật khẩu | Tài khoản hoạt động | /forgot-password/ → /reset-password/ | Email, OTP mô phỏng, mật khẩu mới/xác nhận; kiểm tra OTP, hạn dùng, độ mạnh |
| UC03 | Xem sản phẩm và khuyến mãi | Khách vãng lai, Khách hàng | /, /products/, /product/id/, /promotions/ | Tìm có/không dấu, danh mục, giá, thương hiệu, sắp xếp; size, màu, tồn, đánh giá; không kết quả, hết hàng, ưu đãi chưa bắt đầu/hết hạn |
| UC04 | Liên hệ tư vấn | Khách vãng lai, Khách hàng | /contact/ | Tên, liên lạc, chủ đề, nội dung; kiểm tra và chặn gửi liên tục; yêu cầu Chờ xử lý; mã và thời gian phản hồi dự kiến |
| UC05 | Quản lý giỏ hàng | Khách hàng | /cart/ | Chọn mua, tăng/giảm, xóa có xác nhận, tính tổng; đăng nhập, tồn, giá mới, ngừng bán/hết hàng không được chọn |
| UC06 | Đặt hàng | Khách hàng | /checkout/ | Địa chỉ có sẵn/nhập mới; tên, SĐT, địa chỉ, ghi chú; giao hàng, mã ưu đãi; kiểm tra lại tồn/giá; COD Chờ xác nhận, trực tuyến Chờ thanh toán; giữ hàng, xóa các dòng đã đặt |
| UC07 | Thanh toán | Khách hàng | /payment/id/, /order-success/id/ | QR/MoMo/thẻ mô phỏng; hợp lệ, thất bại, hết hạn, sai thông tin, đang đối soát; tra cứu cùng giao dịch; thành công mới Chờ xác nhận; không ghi nhận lặp |
| UC08 | Quản lý đơn mua | Khách hàng | /account/orders/, /account/orders/id/ | Bộ đếm/lọc trạng thái, tìm mã/sản phẩm, tiến độ/lịch sử; yêu cầu hủy chờ Nhân viên; Giao thành công → xác nhận nhận → Hoàn thành; mua lại phần khả dụng |
| UC09 | Hồ sơ cá nhân | Khách hàng | /account/, /account/addresses/, /account/security/ | Thông tin, ngày sinh, ảnh; địa chỉ thêm/sửa/xóa/mặc định; đổi mật khẩu; kiểm tra trùng email/SĐT, ảnh sai định dạng/dung lượng |
| UC10 | Đánh giá sản phẩm | Khách hàng | Đơn Hoàn thành → hộp thoại; công khai tại /product/id/ | Sao 1–5, nội dung, ảnh; đã mua và đúng chủ sở hữu; một đánh giá/sản phẩm/đơn; sửa/xóa theo thời hạn; điểm trung bình cập nhật |
| UC11 | Quản lý sản phẩm | Admin | /manage/products/, /manage/categories/ | Thêm/sửa/ẩn sản phẩm; danh mục thêm/sửa/xóa khi trống; tên, giá, tồn, màu, size, ảnh, mô tả; đồng bộ cửa hàng |
| UC12 | Quản lý tài khoản | Admin | /manage/accounts/ | Tạo/sửa/phân quyền/khóa/mở/đặt mật khẩu/xóa; tìm/lọc; thông tin duy nhất; không tự khóa/xóa; quyền mới từ lần đăng nhập sau |
| UC13 | Quản lý khuyến mãi | Admin | /manage/promotions/ | Mã, %, tiền, thời gian, điều kiện, phạm vi, lượt; kích hoạt/tạm dừng/kết thúc/xóa; mã trùng, mức giảm/thời gian sai, xung đột sản phẩm; xác nhận sửa chương trình đang diễn ra |
| UC14 | Xử lý đơn hàng | Nhân viên; Admin kế thừa | /manage/orders/ → chi tiết | COD hoặc đã xác minh thanh toán mới tiếp nhận; xử lý → giao → giao thành công; chặn bàn giao khi có yêu cầu hủy; duyệt/từ chối có lý do; sự cố, giao thất bại, giao lại/nhận hoàn |
| UC15 | Cập nhật tồn kho | Nhân viên; Admin kế thừa | /manage/inventory/ | Nhập/xuất/điều chỉnh khả dụng, ghi chú; không âm/quá tồn; cảnh báo <=5; lịch sử người–ngày–lý do; hết hàng đồng bộ cửa hàng |
| UC16 | Hỗ trợ khách hàng | Nhân viên; Admin kế thừa | /manage/support/; /account/support/ | Danh sách/lọc, chi tiết, trao đổi; Đang xử lý/Đã xử lý/Chuyển cấp trên; khách có tài khoản xem và bổ sung thông tin |
| UC17 | Xem báo cáo | Quản lý | /manage/reports/ | Doanh thu, đơn, tồn hiện tại, hiệu quả; kiểm tra kỳ ngày; không dữ liệu hiển thị 0; biểu đồ/bảng; xuất CSV dữ liệu bổ trợ |
| UC18 | Quản lý công việc | Quản lý | /manage/tasks/ | Tạo/giao/sửa/hủy, nội dung, nhân viên hoạt động, thời hạn, ưu tiên, tiến độ; bắt buộc thông tin; từ chối hạn mới trong quá khứ |
| UC19 | Xem phản hồi khách hàng | Quản lý | /manage/feedback/ | Điểm trung bình, lọc sao/người/nội dung, chi tiết sản phẩm/đơn/ngày; đánh giá, góp ý/chuyển cấp; chỉ đọc |

## Luồng mua hàng

~~~mermaid
flowchart LR
  A[Khách chọn sản phẩm] --> B[Đăng nhập & giỏ]
  B --> C[Đặt hàng]
  C -->|COD| E[Chờ xác nhận]
  C -->|Trực tuyến| D[Chờ thanh toán]
  D -->|Kết quả hợp lệ mô phỏng| E
  E --> F[Nhân viên xử lý]
  F --> G[Đang giao]
  G --> H[Giao thành công]
  H -->|Khách xác nhận| I[Hoàn thành]
  I --> J[Đánh giá]
  J --> K[Quản lý xem phản hồi]
~~~

## Luồng hủy

~~~mermaid
flowchart LR
  A[Khách yêu cầu hủy] --> B[Yêu cầu Chờ xử lý]
  B --> C[Nhân viên xem lý do]
  C -->|Chấp nhận| D[Đã hủy & giải phóng hàng giữ]
  C -->|Từ chối và lý do| E[Giữ trạng thái đơn]
  D --> F[Khách theo dõi kết quả]
  E --> F
~~~

## Ranh giới bản phác thảo

Quy trình, kiểm tra đầu vào và trạng thái mô phỏng ở frontend. Lỗi server/network thật, gửi OTP thất bại thật, cổng thanh toán/hoàn tiền thật, giao vận, phân quyền server và xung đột nhiều người dùng là backend ngoài phạm vi. Kho dùng tổng khả dụng theo sản phẩm; size/màu không có sổ kho riêng. Báo cáo tồn thể hiện hiện tại.

Ảnh là ảnh đại diện sản phẩm; chọn màu thay đổi biến thể, không sinh ảnh theo màu. Bộ sưu tập mới lấy các sản phẩm mang nhãn MỚI.
