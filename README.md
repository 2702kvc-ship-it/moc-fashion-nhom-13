# Mộc Fashion

Website Django cho bài tập thương mại điện tử và hệ thống thông tin quản lý của Nhóm 13. Cửa hàng và khu vực vận hành dùng chung API và cơ sở dữ liệu SQL Server. Giao diện dùng JavaScript thuần và ảnh đã có trong dự án.

## Chạy local với Docker Desktop

Mở Docker Desktop ở chế độ Linux containers. Sau khi clone dự án, mở PowerShell trong thư mục chứa `compose.local.yaml` và chạy:

~~~powershell
.\start-local.ps1
~~~

Lần đầu, Docker tải hoặc xây dựng các image, tạo SQL Server, chạy migration và nạp dữ liệu mẫu cho các màn hình sản phẩm, đơn hàng, tồn kho và báo cáo. Khi xong, mở [Mộc Fashion](http://127.0.0.1:8000/). Các lần sau vẫn dùng dữ liệu trên máy bạn. Đổi `MOC_LOCAL_PORT` trong `.env.local` nếu cổng 8000 đang được dùng.

Đăng ký để thử vai trò khách mới hoặc đặt mật khẩu cục bộ cho một tài khoản mẫu. Lệnh sau hỏi mật khẩu trong PowerShell:

~~~powershell
docker compose --env-file .env.local -f compose.local.yaml exec web python manage.py set_local_password khach001@mocfashion-demo.example
~~~

Đổi địa chỉ email trong lệnh thành `nv001@mocfashion-demo.example`, `ql001@mocfashion-demo.example` hoặc `admin001@mocfashion-demo.example` để thử các vai trò còn lại.

- **OTP:** Mặc định, khi đăng ký hoặc đặt lại mật khẩu, mã hiện trong nhật ký Django. Chạy `docker compose --env-file .env.local -f compose.local.yaml logs -f web` để xem. Để gửi thật, điền `MOC_SMTP_USER` và `MOC_SMTP_PASSWORD` bằng tài khoản Gmail và mật khẩu ứng dụng của bạn trong `.env.local`, rồi chạy lại `.\start-local.ps1`.
- **Thanh toán:** Các lựa chọn QR, ví và thẻ mô phỏng có sẵn để thử thành công, thất bại và chờ thanh toán. Để thử MoMo, ZaloPay, VNPAY hoặc ShopeePay, điền thông tin merchant sandbox trong `.env.local` theo [tài liệu cấu hình thanh toán](docs/BACKEND.md#cấu-hình-sandbox).
- **Dừng web:** Chạy `docker compose --env-file .env.local -f compose.local.yaml down`. CSDL vẫn nằm trong volume Docker. Dùng `.\start-local.ps1` để mở lại.

Các tệp cấu hình chứa thông tin cá nhân được tạo trên từng máy. Mã nguồn đã gồm migration và chương trình tạo dữ liệu hư cấu, đủ để mọi thành viên tạo một CSDL riêng từ đầu.

## Chạy website

Mở PowerShell tại thư mục dự án rồi chạy các lệnh sau. Máy hiện tại đã có môi trường .venv và database MocFashion_Nhom13.

~~~powershell
.\.venv\Scripts\python.exe manage.py migrate
.\start.ps1
~~~

Chạy bằng `start.ps1` hoặc `CHAY_WEB.bat`. Nếu đã có tệp cấu hình demo cục bộ, mở [Mộc Fashion với MoMo Sandbox](http://127.0.0.1:8001/). Chế độ backend thông thường dùng [cổng 8000](http://127.0.0.1:8000/) và có thể mở bằng <code>.\start.ps1 -Backend</code>. Tham số `-Port` cho phép chỉ định cổng khác.

Trên máy khác, tạo .venv, cài requirements.txt và Microsoft ODBC Driver 17 hoặc 18, sau đó tạo database SQL Server trước khi chạy migrate. Xem [cấu hình backend](docs/BACKEND.md) để biết các biến MOC_DB_*, SMTP và thanh toán.

Để nhóm truy cập từ xa qua một URL HTTPS, dùng [bộ Docker Compose cho máy chủ](docs/DEPLOY.md).

## Dùng thử theo vai trò

Cửa hàng công khai đọc danh mục, sản phẩm, đánh giá và ưu đãi từ SQL Server. Khách có thể đăng ký qua giao diện. Trong cấu hình phát triển mặc định, mã OTP hiện ở cửa sổ đang chạy Django.

Các tài khoản do seed_demo tạo sẵn có mật khẩu chưa dùng được. Có thể đặt mật khẩu cho tài khoản mẫu cần trình bày. Lệnh yêu cầu nhập và xác nhận mật khẩu tại Terminal.

~~~powershell
.\.venv\Scripts\python.exe -X utf8 manage.py set_local_password khach001@mocfashion-demo.example
~~~

| Vai trò | Email mẫu | Màn hình chính |
| --- | --- | --- |
| Khách hàng | khach001@mocfashion-demo.example | Giỏ hàng, thanh toán, đơn mua, địa chỉ, đánh giá, hỗ trợ |
| Nhân viên | nv001@mocfashion-demo.example | Đơn hàng, tồn kho, hỗ trợ và công việc được giao |
| Quản trị viên | admin001@mocfashion-demo.example | Sản phẩm, danh mục, tài khoản, khuyến mãi và vận hành |
| Quản lý | ql001@mocfashion-demo.example | Báo cáo, phân công công việc và phản hồi khách hàng |

Lặp lại lệnh set_local_password với email của từng vai trò muốn thử. Phiên đăng nhập do Django quản lý. Để trình bày nhiều vai trò cùng lúc, dùng các hồ sơ trình duyệt riêng hoặc một cửa sổ thường và một cửa sổ riêng tư.

### Một vòng mua hàng

1. Khách đăng nhập, mở mẫu sản phẩm, chọn màu và kích cỡ còn hàng, thêm vào giỏ rồi vào Đặt hàng.
2. Chọn địa chỉ và phương thức thanh toán. Với **Thanh toán trực tuyến**, chọn cổng ngay trên trang đặt hàng. Bấm **Xem báo giá**, kiểm tra tổng tiền, rồi bấm **Xác nhận đặt hàng**.
3. Với COD, nhân viên tiếp nhận, bàn giao và ghi mã biên nhận khi giao thành công. Với thanh toán trực tuyến, dùng phương thức mô phỏng hoặc một cổng sandbox đã cấu hình.
4. Khách xác nhận đã nhận hàng, sau đó có thể đánh giá ngay dưới phần đánh giá trên trang sản phẩm. Quản lý xem số liệu và đánh giá trong khu vực quản lý.

Nút **Tin nhắn** ở góc dưới bên phải mở khung chat ngay trên trang. Khách đăng nhập để nhắn với shop. Nhân viên, quản lý và admin thấy danh sách các cuộc trò chuyện và có thể trả lời bằng văn bản hoặc ảnh.

Ở khu vực vận hành, quản trị viên và quản lý đều có mục **Báo cáo**. Tab **Tổng quan** lọc theo khoảng ngày và hiển thị tiền thực thu, đơn đặt, số hàng giao thành công, tồn kho và xếp hạng khách hàng, sản phẩm. CSV tổng quan xuất các chỉ tiêu theo kỳ.

Mộc Fashion có tích hợp sandbox MoMo, VNPAY, ShopeePay và ZaloPay. Mỗi cổng cần thông tin merchant thử nghiệm và URL nhận thông báo qua HTTPS. [Cấu hình các cổng thanh toán](docs/BACKEND.md#cấu-hình-sandbox).

## Dữ liệu và mã nguồn

Lệnh <code>.\.venv\Scripts\python.exe -X utf8 manage.py seed_demo</code> tạo bộ dữ liệu mẫu trên database phát triển. Lệnh nhận ra bộ mẫu đã có khi chạy lại. Bộ mẫu gồm 300 khách, 30 nhân viên, 3 quản lý, 2 admin, 80 mẫu sản phẩm, 240 biến thể SKU, 80 chương trình cùng đơn hàng và hoạt động kho.

Sau khi tạo bộ mẫu, lệnh dưới đây bổ sung ảnh theo màu và cỡ S, M, L, XL cho các mẫu quần áo. Túi và phụ kiện dùng cỡ Freesize. Các cỡ cùng màu dùng chung ảnh, mỗi SKU mới có một giao dịch nhập kho mẫu. Có thể chạy lại lệnh để áp dụng danh sách ảnh đã cập nhật.

~~~powershell
.\.venv\Scripts\python.exe -X utf8 manage.py enrich_demo_catalog --images banhang/management/demo_catalog_images.json
~~~

Bộ mẫu đầy đủ có 870 SKU và 240 ảnh theo cặp mẫu–màu. Trình duyệt tải ảnh trực tiếp từ các URL trong CSDL. Danh sách [nguồn ảnh](docs/NGUON_THIET_KE.md#ảnh-danh-mục-sql-server) ghi nơi nhóm có thể tra cứu ảnh theo từng mẫu và màu.

Trong **Quản lý → Sản phẩm**, tạo mẫu trước, sau đó vào **Quản lý biến thể** để thêm các cặp màu và kích cỡ, giá, ảnh, khuyến mãi và tồn ban đầu. Cửa hàng hiển thị một ô cho mỗi mẫu đang bán có biến thể đang bán. Dữ liệu tồn hiển thị theo từng SKU và được tính từ sổ kho cùng lượng đang giữ.

| Thành phần | Đường dẫn |
| --- | --- |
| Khung website | [templates/shop.html](templates/shop.html) |
| Kết nối API, CSRF và điều hướng | [api.js](static/js/shop/api.js), [site.js](static/js/shop/site.js) |
| Cửa hàng, giỏ và thanh toán | [store.js](static/js/shop/store.js) |
| Đăng nhập, hồ sơ, đơn mua và hỗ trợ | [account.js](static/js/shop/account.js), [orders.js](static/js/shop/orders.js), [support.js](static/js/shop/support.js) |
| Màn hình vận hành | [manage-admin.js](static/js/shop/manage-admin.js), [manage-staff.js](static/js/shop/manage-staff.js), [manage-manager.js](static/js/shop/manage-manager.js) |
| Giao diện và responsive | [style.css](static/css/style.css), [shop.css](static/css/shop.css) |
| API và nghiệp vụ | [banhang/api](banhang/api), [banhang/services](banhang/services) |
| Đặc tả API và vận hành | [BACKEND.md](docs/BACKEND.md) |

Các migration của banhang quản lý 25 bảng nghiệp vụ. Migration 0004 thêm lớp mẫu sản phẩm và giữ ID của các SKU hiện có. Migration 0005 thêm HoiThoai và TinNhan, còn 0006 thêm ThongBao. Bảng django_session lưu phiên đăng nhập và django_migrations lưu lịch sử migration.

## Kiểm thử

~~~powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe -X utf8 manage.py test banhang.tests --noinput
~~~

Kiểm thử tích hợp chạy trên database SQL Server kiểm thử riêng. Có thể dùng DevTools xem các request /api/v1/ để kiểm tra dữ liệu hoặc đọc mã lỗi. Khi sửa frontend, bắt đầu từ tệp nghiệp vụ tương ứng trong static/js/shop.

## Bản mẫu trình duyệt

Chạy <code>.\start.ps1 -Prototype</code> nếu cần trình bày bản mẫu lưu dữ liệu trong trình duyệt. Các tài khoản và mật khẩu ghi trong [kịch bản bản mẫu](docs/KICH_BAN_DEMO.md) thuộc chế độ này. Tài liệu [đối chiếu use case](docs/DOI_CHIEU_USECASE.md) và [nguồn ảnh](docs/NGUON_THIET_KE.md) được giữ để nhóm tham khảo cho báo cáo.

