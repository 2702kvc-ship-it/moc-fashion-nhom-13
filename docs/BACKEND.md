# Backend Django Mộc Fashion

Backend bám theo đặc tả Buổi 2, các sơ đồ tuần tự Buổi 3 và ERD 22 bảng của báo cáo thương mại điện tử Nhóm 13. Phần dưới dùng số UC trong đặc tả chi tiết, nơi UC03 là xem sản phẩm và quên mật khẩu thuộc UC02.

## Chạy trên máy nhóm

Mở PowerShell tại thư mục dự án. Cấu hình mặc định kết nối SQL Server local bằng Windows Authentication và dùng database MocFashion_Nhom13.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate --settings=config.settings_sqlserver
.\start.ps1 -Backend
~~~

Mở [cửa hàng Mộc Fashion](http://127.0.0.1:8000/) hoặc thử [API danh sách sản phẩm](http://127.0.0.1:8000/api/v1/products/). Các màn hình thật tại / và /manage/ dùng chung API Django và dữ liệu SQL Server. Có thể chỉ định cổng khác bằng `.\start.ps1 -Port 8001`.

Migration sessions thêm bảng hạ tầng django_session. Migration 0004 của banhang tách mẫu sản phẩm khỏi SKU. Migration 0005 thêm HoiThoai và TinNhan, nâng số bảng nghiệp vụ lên 24. Tài khoản do seed_demo tạo có mật khẩu chưa dùng được. Lệnh sau đặt mật khẩu riêng cho một tài khoản thử nghiệm có sẵn bằng cách nhập ẩn. Email trong ví dụ cần thay bằng email thật sự có trong dữ liệu mẫu.

~~~powershell
.\.venv\Scripts\python.exe manage.py set_local_password email@mocfashion-demo.example --settings=config.settings_sqlserver
~~~

Để gửi mã đăng ký và đặt lại mật khẩu qua Gmail trên Windows, bật xác minh hai bước cho tài khoản gửi rồi [tạo Mật khẩu ứng dụng Google](https://support.google.com/accounts/answer/185833?hl=vi). Chạy `powershell.exe -ExecutionPolicy RemoteSigned -File .\start.ps1 -ConfigureGmail` trong thư mục dự án. Nhập email gửi và mật khẩu ứng dụng tại lời nhắc ẩn. Sau khi Gmail xác nhận đăng nhập SMTP, trình khởi động lưu mật khẩu bằng Windows DPAPI cho tài khoản Windows hiện tại và chạy lại website. Những lần chạy sau tự dùng cấu hình đã lưu.

Trên môi trường triển khai, cấu hình `MOC_SMTP_HOST=smtp.gmail.com`, `MOC_SMTP_PORT=587`, `MOC_SMTP_TLS=1`, `MOC_SMTP_USER` và `MOC_SMTP_PASSWORD` qua kho bí mật của môi trường. Có thể đặt `MOC_EMAIL_FROM` để thêm tên hiển thị, dùng cùng địa chỉ với tài khoản SMTP. Chế độ phát triển chưa cấu hình SMTP ghi email vào cửa sổ chạy server. `MOC_SUPPORT_INBOX` là tùy chọn nhận thư báo yêu cầu hỗ trợ mới.

## Đường dẫn và quyền

Các đường dẫn trong bảng đều có tiền tố /api/v1/. Giữ dấu / cuối đường dẫn. ID trong đường dẫn là PK của bảng tương ứng.

| UC | Quyền | Endpoint và hành động |
| --- | --- | --- |
| 01 | Khách vãng lai | POST auth/register/ tạo tài khoản chờ xác thực. POST auth/otp/ cấp lại mã DANG_KY. POST auth/verify/ xác thực mã. |
| 02 | Mọi tài khoản | POST auth/login/ nhận dinh_danh (email hoặc SĐT) và mat_khau. GET auth/session/ đọc phiên. POST auth/logout/ kết thúc phiên. POST auth/otp/ và auth/verify/ nhận muc_dich DAT_LAI_MAT_KHAU cho luồng đặt lại mật khẩu. |
| 03 | Công khai | GET categories/, products/, products/{id}/, products/{id}/reviews/ và promotions/. ID trong URL chi tiết là san_pham_id của mẫu. Danh sách có bộ lọc q, danh_muc_id, thuong_hieu, mau_sac, kich_co, khoảng giá và thứ tự giá. |
| 04 | Công khai | POST support/contact/ nhận ho_ten, email_lien_he hoặc so_dien_thoai_lien_he, chu_de, noi_dung, loai tùy chọn. Khách có phiên có thể đính kèm don_hang_id và bien_the_san_pham_id. |
| 05 | Khách hàng | GET cart/ đọc giỏ. POST cart/ cộng số lượng từ bien_the_san_pham_id, so_luong. PATCH cart/{bien_the_san_pham_id}/ cập nhật so_luong và/hoặc da_chon. DELETE cùng đường dẫn xóa SKU khỏi giỏ. |
| 06 | Khách hàng | POST checkout/quote/ báo giá. POST checkout/ dùng mã xac_nhan_gia và địa chỉ để đặt đơn. |
| 07 | Khách hàng và cổng | GET payment-methods/ liệt kê cổng đang bật. GET/POST orders/{id}/payments/ liệt kê hoặc mở giao dịch. GET payments/{id}/ đọc trạng thái, POST cùng đường dẫn chủ động đối soát. Các đường dẫn nhận kết quả theo bảng bên dưới. |
| 08 | Khách hàng | GET orders/ và orders/{id}/. Lọc danh sách bằng q, trang_thai. POST orders/{id}/actions/cancel/ kèm ly_do. POST actions/receive/ xác nhận nhận hàng và actions/buy-again/ mua lại. Hai đường dẫn sau cũng bắt đầu bằng orders/{id}/. |
| 09 | Khách hàng | GET/PATCH me/, POST me/password/, GET/POST me/addresses/, GET/PUT/DELETE me/addresses/{id}/, POST me/addresses/{id}/default/, POST images/. |
| 10 | Khách hàng | POST/PATCH/DELETE orders/{order_id}/lines/{line_id}/review/. Dữ liệu viết gồm so_sao, noi_dung, danh sách anh tùy chọn. PATCH chấp nhận từng trường. |
| 11 | Admin | GET/POST management/products/ và management/categories/. GET/PATCH/DELETE đường dẫn chi tiết. POST management/products/{id}/variants/ thêm SKU. GET/PATCH/DELETE management/products/{id}/variants/{variant_id}/ quản lý SKU. Lệnh ẩn mẫu hoặc SKU cần phien_ban qua query. Chỉ xóa danh mục rỗng. |
| 12 | Admin | GET/POST management/accounts/. GET/PATCH/DELETE management/accounts/{id}/. DELETE chuyển VO_HIEU để giữ quan hệ trong lịch sử. |
| 13 | Admin | GET/POST management/promotions/. GET/PATCH/DELETE management/promotions/{id}/. Gán phạm vi bằng khuyen_mai_id trên SKU. Gỡ gán bằng null. |
| 14 | Nhân viên, Admin | GET management/orders/ và management/orders/{id}/. POST state/, cancel-decision/, return/ dưới đường dẫn chi tiết. GET/POST payments/{payment_id}/ dưới đường dẫn chi tiết để xem hoặc đối soát. |
| 15 | Nhân viên, Admin | GET management/inventory/. GET/POST management/inventory/{product_id}/movements/. Tạo bút toán với loai, chenh_lech có dấu và ly_do. |
| 16 | Khách hàng, Nhân viên và Admin | Khách dùng GET support/, GET support/{id}/ và POST support/{id}/replies/. Nội bộ dùng GET management/support/, GET/PATCH management/support/{id}/, POST replies/ và POST replies/{reply_id}/retry/ dưới chi tiết. |
| 17 | Quản lý | GET management/reports/{loai}/ với doanh-thu, don-hang, ton-kho hoặc hieu-qua. Tham số tu_ngay và den_ngay là ngày YYYY-MM-DD. Thêm format=csv để tải bảng. |
| 18 | Quản lý, Nhân viên | Quản lý dùng GET management/task-assignees/ và GET/POST management/tasks/, GET/PATCH/DELETE management/tasks/{id}/. Nhân viên dùng GET management/my-tasks/ và PATCH management/my-tasks/{id}/ cho công việc được giao. |
| 19 | Quản lý | GET management/feedback/ với loai_phan_hoi=danh-gia hoặc ho-tro. GET management/feedback/{loai}/{id}/ xem chi tiết. |
| Chat | Khách hàng và nội bộ | GET chat/ liệt kê hội thoại. GET chat/{id}/messages/ xem tin nhắn, nhận after hoặc before theo mã tin. POST chat/send/ dùng multipart/form-data với noi_dung, ảnh anh tùy chọn và hoi_thoai_id khi trả lời. GET chat/images/{id}/ trả ảnh cho người có quyền đọc hội thoại. |

## Tích hợp giao diện

Trang sản phẩm đọc `co_the_danh_gia` từ GET products/{id}/reviews/. Danh sách chứa các dòng sản phẩm của khách đang đăng nhập trong đơn đã hoàn thành và chưa đánh giá. Biểu mẫu gửi vào API đánh giá của dòng đơn.

Mỗi khách có một hội thoại với cửa hàng, được tạo khi khách gửi tin đầu tiên. Khách chỉ đọc hội thoại của mình. Nhân viên, quản lý và admin dùng chung hộp thư và có thể trả lời. Mỗi tin nhắn có thể đính kèm một ảnh JPEG, PNG hoặc WebP tối đa 5 MB. Ảnh được chuyển thành JPEG, lưu trong SQL Server và đọc qua API có xác thực. Khung chat đang mở kiểm tra tin mới khoảng mỗi 3,5 giây.

- Khởi tạo cookie bằng GET csrf/. Gửi cookie phiên và header X-CSRFToken cho POST, PATCH, PUT và DELETE. Cùng tên miền, fetch mặc định gửi cookie. Đọc lại CSRF token sau khi đăng nhập, đăng xuất hoặc đổi mật khẩu vì Django xoay token. Cookie phiên HttpOnly.
- Request mặc định là JSON. Ngày giờ gửi theo ISO 8601 có múi giờ, ví dụ 2026-12-16T15:00:00+07:00. Gửi tiền bằng chuỗi thập phân và định dạng VND ở trình duyệt. Response tiền thường là chuỗi.
- Thành công trả đối tượng data. Lỗi trả error.code và error.message. Mã 401 yêu cầu phiên, 403 thiếu quyền hoặc CSRF, 404 không thấy hoặc bản ghi không thuộc người dùng, 409 xung đột, 429 quá tần suất. Danh sách phân trang dùng limit và offset, tối đa 100 dòng mỗi lần.
- Đăng ký nhận ho_ten, email, so_dien_thoai, mat_khau, xac_nhan_mat_khau. Kết quả otp_da_gui cho biết thư đã được gửi hay cần cấp lại mã. Xác thực nhận email và otp 6 chữ số. Đặt lại mật khẩu dùng cùng trường mật khẩu và xác nhận ở auth/verify/. Đổi mật khẩu qua me/password/ bổ sung mat_khau_hien_tai.
- Cập nhật email hoặc SĐT trong me/ cần mat_khau_hien_tai. Khi đổi email, tài khoản tạm chờ xác thực địa chỉ mới và kết thúc phiên cũ. Địa chỉ giao nhận có ho_ten, dia_chi, so_dien_thoai_lien_he, email_lien_he tùy chọn và la_mac_dinh tùy chọn.
- Ảnh nhận URL HTTP(S), đường dẫn ảnh tĩnh của dự án hoặc URL do POST images/ trả về. Upload multipart với trường anh, JPEG/PNG/WebP tối đa 5 MB. Server giải mã, bỏ metadata và lưu JPEG. URL ảnh từ web phải trỏ thẳng tới ảnh, có quyền sử dụng và cho phép hiển thị từ website. Dùng làm src, ví dụ /static/img/p1.jpg. Trong môi trường triển khai, web server hoặc storage sẽ phục vụ /media/ và /static/.
- Khi sửa sản phẩm hoặc công việc, gửi phien_ban từ GET gần nhất. Nếu trả stale_version, tải lại dữ liệu trước khi lưu. DELETE cho hai tài nguyên nhận phien_ban qua query string.

### Một vòng đặt hàng COD

1. POST cart/ với {"bien_the_san_pham_id":42,"so_luong":2}. Dùng mã biến thể còn hàng trong mảng bien_the từ GET products/{san_pham_id}/.
2. POST checkout/quote/ với {"kenh_thanh_toan":"COD","phuong_thuc_van_chuyen":"TIEU_CHUAN"}. Thêm ma_giam_gia nếu có.
3. Hiển thị báo giá cho khách. POST checkout/ với các trường đã báo giá, xac_nhan_gia nhận ở bước 2 và thong_tin_ca_nhan_id. Hoặc thay ID bằng đối tượng giao_nhan gồm ho_ten, dia_chi, so_dien_thoai_lien_he. Có thể gửi ghi_chu. Mã xác nhận dùng trong 15 phút. Khi giá, phí hoặc giỏ thay đổi, lấy báo giá mới rồi để khách xác nhận lại.
4. Nhân viên dùng POST management/orders/{id}/state/ với trang_thai lần lượt là DANG_XU_LY, DANG_GIAO, GIAO_THANH_CONG. Bước giao thành công COD có số tiền dương cần ma_bien_nhan_cod. Khi giao thất bại dùng GIAO_THAT_BAI và ghi_chu. Nhận hàng hoàn dùng return/ với bien_the_san_pham_id, so_luong và ly_do. Nếu khách đã gửi yêu cầu hủy, dùng cancel-decision/ với chap_nhan và ly_do_tu_choi khi từ chối.
5. Khách dùng actions/receive/ để đơn sang HOAN_THANH và mở đánh giá.

### Thanh toán trực tuyến

Dùng TRUC_TUYEN ở bước 2 và 3. POST orders/{id}/payments/ nhận nha_cung_cap và khoa_chong_trung là UUID. Giữ cùng UUID khi gửi lại cùng yêu cầu do lỗi kết nối. Mở checkout_url được trả về. Khách nhập thông tin thanh toán trên trang của cổng sandbox. Khi cổng đưa khách trở về /payment/{id}/, trình duyệt yêu cầu backend tra cứu nếu giao dịch đang chờ. Nút **Đối soát** gọi POST payments/{id}/. Chỉ tạo UUID cho lần thử mới khi lần cũ có kết quả thất bại.

Chế độ phát triển có DEMO_QR, DEMO_WALLET và DEMO_CARD. Trang checkout mô phỏng nhận lựa chọn thành công, thất bại hoặc đang đối soát. Cấu hình MOC_DEMO_PAYMENTS=0 để tắt các phương thức này.

#### Cấu hình sandbox

Để chạy MoMo demo trên máy này, dùng `.\start.ps1 -SandboxDemo -Port 8001` với tệp cục bộ `.moc-payment-demo.json`. Sau khi xác nhận đơn, khách sang trang MoMo. Khi khách quay về, Django tra cứu giao dịch bằng API sandbox. Chế độ demo chỉ dùng host loopback và xác minh qua API tra cứu. [MoMo Test App](https://developers.momo.vn/v3/docs/payment/onboarding/test-instructions/).

Điền thông tin merchant sandbox vào biến môi trường của tiến trình Django, rồi khởi động lại. Bật từng cổng bằng cách điền đủ các biến tương ứng. Dùng tên miền HTTPS của môi trường thử nghiệm trong `MOC_PAYMENT_PUBLIC_ORIGIN` và đưa tên miền đó vào `MOC_ALLOWED_HOSTS`. Mở cửa hàng trên cùng tên miền để trình duyệt giữ phiên khi quay về. Nếu máy chủ đứng sau reverse proxy do nhóm quản lý, đặt `MOC_TRUST_PROXY_HTTPS=1` khi proxy đã thay thế header `X-Forwarded-Proto` từ client. Dùng tài khoản thử nghiệm riêng cho môi trường được truy cập qua Internet.

| Cổng | Biến môi trường | Đăng ký URL nhận kết quả và lấy thông tin thử nghiệm |
| --- | --- | --- |
| MoMo | `MOC_MOMO_PARTNER_CODE`, `MOC_MOMO_ACCESS_KEY`, `MOC_MOMO_SECRET_KEY` | POST `/api/v1/payments/momo/ipn/`, được gửi trong yêu cầu tạo giao dịch. [MoMo for Business](https://developers.momo.vn/v3/vi/docs/payment/onboarding/merchant-profile/) · [Ví MoMo](https://developers.momo.vn/v3/docs/payment/api/wallet/onetime/) · [IPN](https://developers.momo.vn/v3/docs/payment/api/result-handling/notification/) |
| VNPAY | `MOC_VNPAY_TMN_CODE`, `MOC_VNPAY_HASH_SECRET` | GET `/api/v1/payments/vnpay/ipn/`, đăng ký URL đầy đủ với VNPAY. Khi tra cứu từ máy chủ có thể đặt `MOC_VNPAY_QUERY_IP` theo IP của máy chủ. [Đăng ký sandbox và thẻ test](https://sandbox.vnpayment.vn/apis/docs/gioi-thieu/) · [Thanh toán và IPN](https://sandbox.vnpayment.vn/apis/docs/thanh-toan-pay/pay.html) |
| ZaloPay | `MOC_ZALOPAY_APP_ID`, `MOC_ZALOPAY_KEY1`, `MOC_ZALOPAY_KEY2` | POST `/api/v1/payments/zalopay/callback/`, được gửi khi tạo giao dịch. Dùng App ID và khóa merchant sandbox của nhóm. [Bắt đầu](https://developer.zalopay.vn/v2/start/) · [API v2](https://developer.zalopay.vn/v2/general/overview.html) |
| ShopeePay | `MOC_SHOPEEPAY_CLIENT_ID`, `MOC_SHOPEEPAY_SECRET_KEY`, `MOC_SHOPEEPAY_MERCHANT_EXT_ID`, `MOC_SHOPEEPAY_STORE_EXT_ID` | POST `/api/v1/payments/shopeepay/callback/`, đăng ký trong quá trình onboarding. Cần quyền dùng Checkout with ShopeePay tại Việt Nam. [Onboarding](https://product.shopeepay.com/integration/get-started) · [Wallet checkout v3](https://product.shopeepay.com/integration/api/checkout-with-shopeepay) |

MoMo tiếp tục đọc `MOC_MOMO_REDIRECT_URL` và `MOC_MOMO_IPN_URL` khi chưa có `MOC_PAYMENT_PUBLIC_ORIGIN`. Giữ khóa trong môi trường chạy backend. Kiểm tra `GET /api/v1/payment-methods/` để biết cổng nào đã bật. Sau đó tạo đơn trực tuyến, mở cổng, thử một giao dịch sandbox và kiểm tra trạng thái trong trang đơn mua.

ZaloPay cần tài khoản Gateway trả `order_url` HTTPS để chuyển sang trang thanh toán. App demo 553 chỉ cấp dữ liệu QR nên màn hình đặt hàng khóa lựa chọn này cho giao dịch mới. [Thông số tạo đơn ZaloPay](https://docs.zalopay.vn/docs/specs/order-create/).

Khi khách từ chối thanh toán trên ZaloPay, backend kiểm tra checksum bằng `MOC_ZALOPAY_KEY2` và tra cứu giao dịch. Nếu giao dịch chưa thanh toán, backend yêu cầu ZaloPay đóng phiên. Khi cổng xác nhận hủy, khách có thể chọn cổng khác trên cùng đơn nếu đơn còn hạn. Nếu kết quả hủy chưa rõ, web tiếp tục đối soát phiên cũ. [API hủy đơn ZaloPay](https://docs.zalopay.vn/docs/specs/order-cancel/)

IPN và callback xác minh chữ ký, mã merchant, mã giao dịch và số tiền. Kết quả từ lượt chuyển hướng của trình duyệt chỉ kích hoạt tra cứu qua kết nối máy chủ. Một đơn có tối đa một khoản thu hợp lệ. Khi cổng gửi lại kết quả, backend dùng bản ghi đã xử lý. Đơn quá hạn nhận thanh toán thành công được chuyển sang quy trình hỗ trợ hoàn tiền.

### Vận hành và chỉnh sửa

- Lên lịch chạy định kỳ expire_reservations để đổi đơn quá hạn sang HET_HAN và giải phóng lượng giữ. Khi bật cổng sandbox, chạy thêm reconcile_payments để truy vấn giao dịch chưa rõ kết quả. Chạy hai lệnh với --settings=config.settings_sqlserver. Backend lưu phiếu HOAN_TIEN, giao dịch và thông tin đối chiếu để nhân viên xử lý. Việc chi hoàn tiền và đồng bộ hãng vận chuyển cần tích hợp đối tác.
- Đơn trực tuyến giữ hàng 30 phút. Giao tiêu chuẩn mặc định 30.000₫, miễn phí từ 799.000₫. Giao nhanh 50.000₫. Chính sách giá và chuyển trạng thái ở services/orders.py. Mỗi SKU có tối đa một chương trình. Mã giảm phân bổ vào các dòng hợp lệ theo thứ tự SKU và ghi một lượt cho mỗi chương trình dùng trên đơn. Đánh giá được sửa hoặc ẩn trong 30 ngày từ lúc đăng. MOC_REVIEW_BLOCKED_TERMS nhận danh sách từ hoặc cụm từ chặn, phân cách bằng dấu phẩy.
- Báo cáo doanh thu lấy khoản thu xác minh theo ngày thu, gồm COD đã ghi biên nhận. Đây là số tiền đã thu trước khi xử lý hoàn tiền. Báo cáo đơn lọc theo ngày đặt và hiển thị trạng thái hiện tại. Báo cáo tồn hiển thị số dư hiện tại và đếm bút toán trong kỳ. Báo cáo hiệu quả tổng hợp thao tác xử lý và kết quả giao theo nhân viên.
- Tầng HTTP trong banhang/api/ xử lý request, quyền và response. Tầng banhang/services/ xử lý tài khoản, sản phẩm, giỏ, đơn, thanh toán, kho, hỗ trợ, đánh giá, báo cáo và công việc. Các thao tác ghi nhiều bảng có transaction. Khi điều tra sai số tồn, kiểm tra BienDongKho và ChiTietDonHang.so_luong_dang_giu rồi đọc services/inventory.py.
- Khi xem lỗi thanh toán, đối chiếu don_hang_id, thanh_toan_id, khoa_chong_trung và ma_giao_dich_doi_tac. Giữ cùng giao dịch ở DANG_DOI_SOAT khi cổng chưa xác nhận kết quả. Giao dịch hết hạn giữ hàng và trạng thái tiền được xử lý độc lập.
- Cấu hình triển khai dùng MOC_DEBUG=0, MOC_SECRET_KEY, MOC_ALLOWED_HOSTS và HTTPS. Bộ giới hạn tần suất mặc định dùng bộ nhớ từng tiến trình, phù hợp chạy thử một máy. Cần bộ đếm dùng chung khi triển khai nhiều tiến trình.

## Chạy kiểm thử

~~~powershell
.\.venv\Scripts\python.exe -X utf8 manage.py test banhang.tests --settings=config.settings_sqlserver --noinput
~~~

Django tạo và dọn một database kiểm thử riêng. Các bài kiểm tra thanh toán kiểm tra chữ ký, số tiền, thông tin merchant, mở giao dịch và xử lý kết quả gửi lặp. Bài test dùng phản hồi API sandbox giả lập cho các yêu cầu gọi ra ngoài.

