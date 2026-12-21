# Nguồn thiết kế và tài nguyên

- [EGA Bed trên Sapo](https://themes.sapo.vn/demo/ega-bed): tham khảo banner lớn, cam kết dịch vụ, bộ sưu tập, thẻ sản phẩm, voucher và chân trang.
- MỘC là tên minh họa cho bài tập. HTML/CSS/JS được viết riêng, không sao chép mã template thương mại.
- Biểu tượng SVG trong app.js, không phụ thuộc CDN.
- Font Segoe UI/Arial và Georgia có sẵn trên hệ điều hành.
- Ảnh từ Unsplash, lưu cục bộ bằng download_assets.py.

| Tệp | Nguồn ảnh |
|---|---|
| hero.jpg | https://images.unsplash.com/photo-1483985988355-763728e1935b |
| story.jpg | https://images.unsplash.com/photo-1441986300917-64674bd600d8 |
| p1.jpg | https://images.unsplash.com/photo-1596755094514-f87e34085b2c |
| p2.jpg | https://images.unsplash.com/photo-1595777457583-95e059d581b8 |
| p3.jpg | https://images.unsplash.com/photo-1624378439575-d8705ad7ae80 |
| p4.jpg | https://images.unsplash.com/photo-1521572163474-6864f9cf17ab |
| p5.jpg | https://images.unsplash.com/photo-1591047139829-d91aecb6caea |
| p6.jpg | https://images.unsplash.com/photo-1544816155-12df9643f363 |
| p7.jpg | https://images.unsplash.com/photo-1583496661160-fb5886a0aaaa |
| p8.jpg | https://images.unsplash.com/photo-1434389677669-e08b4cac3105 |

Ảnh minh họa không ngụ ý người mẫu đại diện hay chứng thực cho MỘC.

## Ảnh danh mục SQL Server

[Danh sách ảnh mẫu](../banhang/management/demo_catalog_images.json) ghi URL ảnh, trang tham chiếu và tên nguồn cho từng cặp mẫu–màu. Trang chi tiết sản phẩm hiển thị tên nguồn dưới ảnh. Ảnh minh họa được chọn theo kiểu dáng và màu, một số ảnh dùng sắc độ gần nhất. Trình duyệt lấy ảnh từ máy chủ của nguồn.

- Một số ảnh túi đến từ Amazon.com qua bộ dữ liệu [Amazon Berkeley Objects](https://amazon-berkeley-objects.s3.amazonaws.com/index.html). Xem điều khoản [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) của bộ dữ liệu.
- Ảnh Myntra được tra theo chỉ mục [Fashion Product Images Dataset](https://www.kaggle.com/datasets/paramaggarwal/fashion-product-images-dataset).
- Ảnh Livostyle được tra theo danh mục của [Arcada LLC](https://github.com/arturayupov/womens-fashion-catalog-open-data).
- Các ảnh còn lại ghi trang sản phẩm của nhà cung cấp trong trường `source_page`.
