"""Nội dung hư cấu và ảnh minh họa có sẵn của bộ dữ liệu Mộc Fashion."""

HO = ("Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Đỗ", "Bùi", "Đặng", "Đinh")
TEN_DEM = ("Minh", "Ngọc", "Gia", "Anh", "Bảo", "Thu", "Thanh", "Quỳnh", "Đức", "Hải", "Khánh", "Nhật")
TEN = ("An", "Linh", "Vy", "Nam", "Lan", "Phúc", "My", "Khôi", "Hà", "Trâm", "Hiếu", "Chi", "Tuấn", "Mai")
TINH_THANH = ("Hà Nội", "Hải Phòng", "Đà Nẵng", "TP. Hồ Chí Minh", "Cần Thơ", "Huế", "Bình Dương", "Đồng Nai")

# Tên nhóm, ảnh minh họa, giá tham chiếu, chất liệu, mẫu và màu.
CATALOG = (
    ("Áo sơ mi", 1, 389_000, "cotton pha", (
        "Sơ mi Oxford", "Sơ mi linen", "Sơ mi denim", "Sơ mi cổ Cuba", "Sơ mi sọc",
        "Sơ mi túi hộp", "Sơ mi tay lửng", "Sơ mi dáng rộng", "Sơ mi cổ trụ", "Sơ mi công sở",
    ), ("Trắng ngà", "Xanh denim", "Kem", "Xanh nhạt")),
    ("Đầm", 2, 549_000, "vải mềm có lót", (
        "Đầm maxi", "Đầm midi", "Đầm cổ vuông", "Đầm sơ mi", "Đầm wrap",
        "Đầm hai dây", "Đầm tay phồng", "Đầm chữ A", "Đầm dáng suông", "Đầm thắt eo",
    ), ("Đỏ mận", "Nâu cacao", "Đen", "Hồng đất")),
    ("Quần dài", 3, 439_000, "cotton dệt", (
        "Quần jeans suông", "Quần chinos", "Quần tây ống đứng", "Quần cargo", "Quần jeans cạp cao",
        "Quần linen", "Quần ống rộng", "Quần jogger", "Quần kaki", "Quần culottes",
    ), ("Xanh denim", "Than chì", "Be", "Đen")),
    ("Áo thun", 4, 219_000, "cotton co giãn", (
        "Áo thun cổ tròn", "Áo thun cổ V", "Áo thun sọc nhỏ", "Áo polo", "Áo thun oversized",
        "Áo thun tay dài", "Áo thun pocket", "Áo thun gân", "Áo thun crop", "Áo thun basic",
    ), ("Trắng", "Đen", "Xanh olive", "Hồng phấn")),
    ("Áo khoác", 5, 689_000, "vải dệt có lót", (
        "Áo khoác bomber", "Áo khoác denim", "Áo khoác gió", "Áo khoác dạ ngắn", "Áo khoác utility",
        "Áo khoác blazer", "Áo khoác coach", "Áo khoác lửng", "Áo khoác chần bông", "Áo khoác dài",
    ), ("Cam đất", "Xanh rêu", "Nâu", "Đen")),
    ("Túi và phụ kiện", 6, 179_000, "canvas", (
        "Túi tote canvas", "Túi đeo chéo", "Túi rút", "Túi gập", "Túi laptop",
        "Túi mini", "Túi hobo", "Túi quai bản rộng", "Túi organizer", "Túi hai ngăn",
    ), ("Tự nhiên", "Đen", "Nâu nhạt", "Xanh rêu")),
    ("Chân váy", 7, 389_000, "vải dệt mềm", (
        "Chân váy xếp ly", "Chân váy chữ A", "Chân váy midi", "Chân váy jeans", "Chân váy bút chì",
        "Chân váy quấn", "Chân váy tennis", "Chân váy cạp cao", "Chân váy dáng tulip", "Chân váy dài",
    ), ("Đen", "Nâu", "Kem", "Xám")),
    ("Đồ dệt kim", 8, 499_000, "sợi dệt pha", (
        "Áo choàng dệt kim", "Áo cardigan", "Áo len cổ tròn", "Áo len cổ lọ", "Áo gile len",
        "Áo len tay lửng", "Áo len gân", "Áo len vai rơi", "Áo len cài nút", "Áo len cổ V",
    ), ("Kem", "Nâu hạt dẻ", "Xám sáng", "Olive")),
)

CHU_DE_UU_DAI = (
    "Chọn đồ đi làm", "Tủ đồ tối giản", "Cuối tuần nhẹ nhàng", "Màu của mùa",
    "Cơ bản mỗi ngày", "Khám phá Mộc", "Phối đồ linh hoạt", "Trang phục dạo phố",
    "Dịp đặc biệt", "Lựa chọn theo mùa",
)
CHU_DE_TU_VAN = (
    "Tư vấn chọn kích cỡ", "Hỏi về cách giặt", "Hỏi màu sản phẩm", "Tư vấn phối đồ",
    "Hỏi thời gian giao hàng", "Xem tình trạng đơn",
)
CHU_DE_KHIEU_NAI = ("Cần kiểm tra giao hàng", "Màu nhận được cần đối chiếu", "Thiếu sản phẩm trong kiện")
CHU_DE_GOP_Y = ("Góp ý bộ lọc màu", "Góp ý cách hiển thị phí giao hàng", "Góp ý trang theo dõi đơn")
NHAN_XET = {
    3: ("Dáng ổn, mình mong phần mô tả kích cỡ rõ hơn.", "Màu gần giống ảnh, chất vải ở mức vừa."),
    4: ("Chất liệu dễ mặc, đường may gọn. Sẽ thử thêm màu khác.", "Đóng gói gọn và giao đúng hẹn."),
    5: ("Vừa như mong đợi, mặc thoải mái cả ngày.", "Màu dễ phối, chất vải dễ chịu.", "Đúng kích cỡ, rất hài lòng."),
}

