# Triển khai Mộc Fashion cho nhóm

Bản Docker Compose dùng Django với Gunicorn, SQL Server Express và Caddy. Chỉ Caddy mở cổng ra Internet. SQL Server và Django kết nối qua mạng Docker. Ứng dụng, cơ sở dữ liệu và ảnh tải lên chạy trên máy chủ của nhóm. Thành viên truy cập qua trình duyệt bằng một URL HTTPS.

## Chuẩn bị máy chủ

1. Dùng máy Linux x86-64 có Docker Engine và Docker Compose. Dành khoảng 4 GB RAM trở lên cho bộ demo. [Hướng dẫn SQL Server trên container Linux](https://learn.microsoft.com/en-us/sql/linux/containers/deploy)
2. Trỏ DNS của tên miền dùng thử về IP máy chủ, mở TCP 80 và 443. Khi tên miền trỏ đúng, Caddy sẽ xin chứng chỉ và tự chuyển HTTP sang HTTPS. [Hướng dẫn HTTPS của Caddy](https://caddyserver.com/docs/quick-starts/https)
3. Chép thư mục dự án lên máy chủ và tạo `.env` từ `.env.example`. Điền `MOC_DOMAIN` bằng tên miền, chẳng hạn `moc.tenmien.vn`. Tạo riêng ba bí mật cho `MOC_SECRET_KEY`, `MOC_SA_PASSWORD` và `MOC_DB_PASSWORD`. Ví dụ, chạy lệnh dưới đây ba lần và dùng một giá trị khác nhau cho mỗi mục.

~~~sh
python3 -c 'import secrets; print("Aa1_" + secrets.token_hex(32))'
~~~

Docker dùng SQL Server riêng và bắt đầu với database mới. Ảnh tải lên và dữ liệu SQL được lưu trong volume. File `.env` và thông tin Gmail, tài khoản cùng dữ liệu local nằm ngoài image.

Cấu hình demo bật HSTS cho đúng tên miền được triển khai. Django có thể báo hai tùy chọn mở rộng HSTS sang tên miền con và danh sách preload khi chạy `check --deploy`.

## Khởi chạy và tạo dữ liệu thử

~~~sh
docker compose up -d --build
docker compose ps
docker compose exec web python manage.py seed_demo
docker compose exec web python manage.py enrich_demo_catalog
docker compose exec web python manage.py set_local_password khach001@mocfashion-demo.example
~~~

Lần chạy đầu, dịch vụ `setup` tạo database, chạy migration và thu thập tệp tĩnh trước khi website lên. Trạng thái `Exited (0)` của `setup` là hoàn tất. Có thể xem tiến độ bằng `docker compose logs setup`.

Dùng lệnh `set_local_password` cho các vai trò cần thử. Ví dụ, `nv001@mocfashion-demo.example` là nhân viên, `ql001@mocfashion-demo.example` là quản lý và `admin001@mocfashion-demo.example` là quản trị viên. Cấp mật khẩu thử riêng cho tài khoản được chia sẻ. Sau khi lên máy chủ, gửi URL dạng `https://moc.tenmien.vn/` cho nhóm cùng tài khoản thử.

Để thử đăng ký và quên mật khẩu bằng email thật, điền `MOC_SMTP_USER` và `MOC_SMTP_PASSWORD` trong `.env`, rồi chạy lại `docker compose up -d`. Với Gmail, dùng mật khẩu ứng dụng của tài khoản gửi. Các tài khoản mẫu đã cấp mật khẩu có thể dùng ngay cho luồng mua hàng COD. Muốn thử thanh toán trực tuyến, thêm khóa merchant sandbox của nhóm trong `.env` theo [hướng dẫn các cổng thanh toán](BACKEND.md#cấu-hình-sandbox).

Khi bật thanh toán trực tuyến, đặt lịch chạy `docker compose exec -T web python manage.py expire_reservations` định kỳ từ thư mục dự án để giải phóng tồn kho của đơn hết thời gian thanh toán.

Khi cập nhật mã, chạy lại `docker compose up -d --build`. Giữ volume dữ liệu SQL và ảnh nếu muốn tiếp tục dùng dữ liệu của lần trước.

## Chia sẻ bản demo từ Windows qua Cloudflare

Sau khi Docker Desktop dùng WSL 2 đã chạy Linux Engine và có `cloudflared.exe`, mở PowerShell tại thư mục dự án rồi chạy `powershell.exe -ExecutionPolicy RemoteSigned -File .\deploy\start-tunnel-demo.ps1`. Trình khởi động dùng Cloudflare Quick Tunnel, gắn địa chỉ HTTPS tạm vào cổng 80 của Caddy qua `127.0.0.1:8080` và tạo dữ liệu mẫu trong volume Docker riêng. Có thể đổi cổng nội bộ bằng tham số `-Port`. [Hướng dẫn Cloudflare Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)

Địa chỉ dùng thử và đường dẫn chứa tài khoản mẫu sẽ xuất hiện khi web phản hồi qua tunnel. Trình khởi động dùng lại cấu hình Gmail trong `.moc-gmail.xml` của cùng tài khoản Windows và cấu hình ví sandbox trong `.moc-payment-demo.json`. Bản demo hỗ trợ COD, các ví sandbox đã cấu hình và hai lựa chọn QR ngân hàng, thẻ mô phỏng. Trang mô phỏng cho chọn thành công, thất bại hoặc chờ thanh toán để theo dõi đơn trong dữ liệu mẫu. Khi tiến trình cloudflared dừng hoặc máy tắt, địa chỉ tạm hết hiệu lực.
