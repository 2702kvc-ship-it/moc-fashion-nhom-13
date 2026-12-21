# Kịch bản trình bày 10–15 phút

Chạy Django, mở 127.0.0.1:8000. Chọn **Bản mẫu tương tác → Khôi phục dữ liệu ban đầu** nếu cần bắt đầu sạch. Dùng cùng địa chỉ/cổng để các vai trò nhìn thấy dữ liệu chung.

## 1. Khách vãng lai và tài khoản

1. Trang chủ: nhận diện MỘC, banner, cam kết, danh mục, mã ưu đãi.
2. Sản phẩm: tìm “so mi”, lọc giá/danh mục; thử từ khóa không có kết quả.
3. Chân váy hết hàng: nút thêm giỏ bị khóa.
4. Đăng ký email/SĐT giả chưa dùng, mật khẩu Demo@12345; thử xác nhận không khớp.
5. Thử OTP sai, gửi lại, nhập 123456; đăng ký hoàn tất.
6. Giới thiệu Quên mật khẩu từ trang Đăng nhập.

## 2. Khách hàng đặt đơn và yêu cầu hủy

1. Trang Đăng nhập → nút Khách hàng → Đăng nhập.
2. Sơ mi denim: chọn màu/size M, thêm giỏ; tăng/giảm và chọn mua.
3. Đặt hàng: địa chỉ có sẵn; thử mã SAI rồi HELLOMOC.
4. Chọn COD, xác nhận. Đơn mới ở trạng thái Chờ xác nhận.
5. Chi tiết đơn → Yêu cầu hủy → nhập lý do.
6. Nhấn mạnh yêu cầu đang Chờ xử lý, **đơn chưa bị hủy**.

## 3. Nhân viên và đồng bộ hai phía

1. Đăng xuất, đăng nhập Nhân viên.
2. Đơn hàng → Yêu cầu hủy → đơn vừa tạo.
3. Từ chối kèm lý do hoặc chấp nhận. Chấp nhận mới hủy đơn và trả tồn khả dụng.
4. Với đơn mẫu MOC1027: xác nhận → bàn giao → giao thành công.
5. Tồn kho: thử xuất vượt tồn; sửa số hợp lệ và ghi lý do.
6. Hỗ trợ: trả lời yêu cầu mẫu, cập nhật Đã xử lý.

## 4. Thanh toán trực tuyến

1. Đăng nhập Khách hàng, mở MOC1021, chọn Thanh toán.
2. Xem QR/MoMo/thẻ mô phỏng. Không nhập/chuyển tiền thật.
3. Chọn “Mất kết nối — Đang đối soát”: đơn vẫn Chờ thanh toán.
4. Chọn kết quả hợp lệ, Tra cứu: cùng mã giao dịch, sau xác minh chuyển Chờ xác nhận.

## 5. Nhận hàng, đánh giá và hỗ trợ

1. MOC1022 (Giao thành công) → Đã nhận hàng → Hoàn thành.
2. Gửi đánh giá, xem ở trang sản phẩm và sửa/xóa từ đơn.
3. Yêu cầu hỗ trợ: xem lời Nhân viên đã trả lời, bổ sung thông tin.

## 6. Admin và Quản lý

1. Admin: sửa sản phẩm/giá/trạng thái, xem lại cửa hàng.
2. Tài khoản: phân quyền, thử tự khóa để thấy từ chối.
3. Khuyến mãi: tạo mã; thử mã trùng, mức >100% hoặc thời gian sai.
4. Quản lý: menu tổng quan/báo cáo/công việc/phản hồi.
5. Báo cáo: đổi loại/kỳ, thử ngày đầu sau ngày cuối hoặc kỳ trống.
6. Công việc: giao cho Nhân viên hoạt động, sửa tiến độ, xem các cột.
7. Phản hồi: lọc sao, mở đánh giá mới; **chỉ đọc**, không sửa/xóa.

## Những điểm giải thích trong báo cáo

- Hai phía đồng bộ bộ nhận diện; cấu trúc phù hợp mua sắm hoặc vận hành.
- Dùng mã UC theo đặc tả chi tiết; cần chỉnh bảng danh mục cho thống nhất.
- Đây là mô hình màn hình và kịch bản; phân quyền chỉ minh họa frontend.
- Nêu quy ước OTP/phí ship/sửa đánh giá và giới hạn kho theo sản phẩm.
