# Hướng dẫn thuật toán và sử dụng ứng dụng

Tài liệu này mô tả luồng chạy theo giao diện hiện tại của dự án Coffee Site Selection GIS. Ứng dụng dùng dữ liệu trường học/KTX, đường, quán cà phê và tiện ích để tạo vùng tiềm năng, chấm điểm các vị trí rồi hiển thị kết quả.

## 1. Tiến trình hoạt động của thuật toán theo từng tab

### Tab Tổng quan

Tab này trình bày kết quả tóm tắt sau khi pipeline hoàn tất:

- **Diện tích nghiên cứu:** diện tích ranh giới, đổi từ mét vuông sang hecta.
- **Điểm ứng viên:** số điểm lưới nằm trong vùng tiềm năng.
- **Trường học/KTX:** số đối tượng trong lớp dữ liệu đầu vào.
- **Điểm cao nhất:** điểm của ứng viên xếp đầu.
- **Top 5:** bảng năm vị trí được chọn; có thể tải CSV hoặc GeoJSON.

Tab Tổng quan không tính lại thuật toán. Nó đọc kết quả `top5`, `candidate_points` và các lớp dữ liệu do pipeline tạo ra.

### Tab Bản đồ

Khi mở tab, ứng dụng dựng bản đồ Folium và căn khung theo ranh giới nghiên cứu. Các lớp có thể bật/tắt bằng Layer Control trên bản đồ:

- Ranh giới nghiên cứu.
- Vùng cầu và vùng tiềm năng.
- Trục đường chính.
- Trường học/KTX, quán cạnh tranh và tiện ích.
- Lưới ứng viên (ẩn ban đầu).
- Top 5 vị trí tối ưu.

Legend nằm dưới bản đồ. Màu và nhãn của Legend dùng chung cấu hình với các lớp được vẽ, nên thay đổi màu ở cấu hình sẽ cập nhật chú thích tương ứng.

### Tab Ứng viên

Tab này hiển thị các điểm ứng viên cùng điểm và thuộc tính lân cận. Người dùng chọn điểm tối thiểu để lọc; bảng được sắp xếp theo điểm và các tiêu chí phụ. Khi còn từ hai dòng trở lên, có thể chọn số dòng muốn xem. Khi chỉ còn một dòng, ứng dụng tự hiển thị dòng đó để tránh lỗi slider. Có thể tải toàn bộ kết quả đã lọc thành CSV, kèm kinh độ và vĩ độ.

### Tab Dữ liệu & phương pháp

Tab này liệt kê các lớp dữ liệu đầu vào, số đối tượng và vai trò của chúng, cùng phần mô tả các bước phân tích và hệ tọa độ. Đây là nơi xem lại nguồn tiêu chí mà thuật toán sử dụng.

### Luồng pipeline phía sau các tab

Các tab cùng đọc một kết quả do pipeline chạy theo thứ tự plugin:

```text
mod1: nạp dữ liệu
  → mod2: tạo vùng cầu
  → mod3: trừ vùng cạnh tranh
  → mod4: sinh lưới, chấm điểm, chọn Top 5
  → các tab hiển thị kết quả
```

## 2. Cách thuật toán chọn vị trí

### Bước 1: Nạp dữ liệu và chuẩn hóa tọa độ

Các lớp GeoJSON được nạp ở EPSG:4326. Nếu bật cập nhật quán từ OSM, chương trình truy vấn quán cà phê; khi truy vấn lỗi hoặc không có kết quả, ứng dụng giữ dữ liệu GeoJSON cũ và hiển thị cảnh báo.

Trước các phép đo, dữ liệu được chuyển sang EPSG:32648 để khoảng cách và vùng đệm tính theo mét. Kết quả không gian được chuyển về EPSG:4326 để hiển thị trên bản đồ.

### Bước 2: Tạo vùng cầu

Với bán kính trường học/KTX `R_school` và bán kính đường `R_road`, chương trình buffer quanh từng trường/KTX và tuyến đường, gộp các vùng lại, sau đó cắt theo ranh giới:

```text
Vùng cầu = (Buffer trường/KTX ∪ Buffer đường) ∩ Ranh giới nghiên cứu
```

Phép hợp `∪` có nghĩa vị trí có thể nằm gần trường/KTX **hoặc** gần đường để được xem xét.

### Bước 3: Tạo vùng tiềm năng

Chương trình buffer quanh quán hiện hữu theo `competitor_buffer`, gộp các vùng cạnh tranh rồi trừ khỏi vùng cầu:

```text
Vùng tiềm năng = Vùng cầu − Buffer quán cạnh tranh
```

Chỉ vùng còn lại được dùng để sinh điểm ứng viên. Bán kính tránh cạnh tranh càng lớn thì vùng được giữ lại thường càng nhỏ.

### Bước 4: Sinh lưới điểm

Trong vùng tiềm năng, chương trình tạo tọa độ cách nhau theo `grid_spacing`. Lưới được neo vào bội số của khoảng cách lưới, sau đó `contains_xy` giữ các điểm nằm bên trong vùng. Mỗi điểm được cấp `candidate_id`.

- Khoảng cách lưới nhỏ: nhiều điểm và chi tiết hơn, xử lý lâu hơn.
- Khoảng cách lưới lớn: ít điểm và chạy nhanh hơn, có thể bỏ qua một số vị trí nhỏ.

### Bước 5: Tính bốn tiêu chí

Với khoảng cách `d` tính bằng mét:

- **Nhu cầu:** cộng đóng góp của trường/KTX trong bán kính `demand_radius`; mỗi đối tượng có trọng số `weight`, mặc định là 1. Đóng góp theo khoảng cách là `weight × max(0, 1 − d/demand_radius)`.
- **Tiện ích:** cộng `max(0, 1 − d/nearby_radius)` cho các tiện ích.
- **Cạnh tranh:** tính tương tự tiện ích đối với quán cà phê; điểm cạnh tranh lớn làm giảm điểm tổng.
- **Tiếp cận:** `max(0, 1 − khoảng_cách_đến_đường/300)`. Vị trí càng gần đường thì điểm tiếp cận càng cao.

Ba giá trị nhu cầu, tiện ích và cạnh tranh được chuẩn hóa min–max về khoảng 0 đến 1. Nếu mọi điểm có cùng giá trị cho một tiêu chí, tiêu chí chuẩn hóa đó bằng 0.

### Bước 6: Tính điểm tổng và chọn Top 5

Trọng số người dùng nhập được tự chuẩn hóa để tổng bằng 1. Điểm tổng:

```text
score = 100 × (
  w_demand × demand_norm
  + w_amenity × amenity_norm
  + w_access × access_score
  + w_competition × (1 − competition_norm)
)
```

Điểm nằm trong thang 0–100. Nếu tổng trọng số bằng 0, chương trình gán điểm 0 và ghi cảnh báo trạng thái.

Ứng viên được xếp theo điểm giảm dần; nếu bằng điểm, thứ tự tọa độ giúp kết quả ổn định. Khi chọn Top 5, một điểm chỉ được nhận nếu cách các điểm đã chọn ít nhất `min_top_distance`, để hạn chế năm đề xuất tập trung sát nhau.

## 3. Hướng dẫn dùng thanh bên để chạy thuật toán

### Bước 1: Chọn giao diện và dữ liệu

1. Ở mục **Giao diện**, chọn Sáng hoặc Tối. Thiết lập này chỉ đổi cách trình bày.
2. Trong nhóm **Dữ liệu**, có thể bật **Cập nhật quán từ OSM**. Khi chạy, nếu OSM không phản hồi hoặc trả về rỗng, ứng dụng báo rõ và tiếp tục dùng `data/competitors.geojson`.
3. Để chạy không phụ thuộc mạng, để checkbox OSM tắt.

### Bước 2: Chọn tham số vùng cầu

- **Bán kính trường/KTX (m):** mặc định 600 m. Tăng để mở rộng vùng quanh nơi tập trung sinh viên.
- **Bán kính trục đường (m):** mặc định 180 m. Tăng để đưa thêm khu vực gần đường vào vùng cầu.

Hai vùng được hợp lại, vì vậy vùng cầu có thể gồm nơi gần trường/KTX hoặc nơi gần đường.

### Bước 3: Chọn tham số cạnh tranh

- **Bán kính tránh quán hiện hữu (m):** mặc định của thanh hiện tại là 180 m. Khu vực nằm trong buffer quanh quán bị loại khỏi vùng cầu.
- Nếu kết quả không còn điểm ứng viên, giảm bán kính cạnh tranh hoặc tăng bán kính vùng cầu, sau đó chạy lại.

### Bước 4: Chọn tham số chấm điểm

- **Khoảng cách lưới ứng viên (m):** mặc định 100 m. Chọn nhỏ để lấy lưới dày hơn.
- **Bán kính tiện ích lân cận (m):** mặc định 400 m; dùng để tính mức gần tiện ích và quán cạnh tranh.
- **Bán kính ảnh hưởng trường/KTX (m):** mặc định 800 m; dùng cho tiêu chí nhu cầu.
- **Khoảng cách tối thiểu Top 5 (m):** mặc định 400 m; tăng để các đề xuất phân bố xa nhau hơn.
- **Trọng số nhu cầu, tiện ích, tiếp cận, cạnh tranh:** bốn thanh này thể hiện mức ưu tiên tương đối. Ứng dụng tự chia từng trọng số cho tổng của chúng trước khi tính điểm. Có thể đặt một trọng số bằng 0 để bỏ tiêu chí đó; không đặt cả bốn bằng 0 vì khi ấy điểm tổng bằng 0.

### Bước 5: Chạy và đọc kết quả

1. Bấm **Chạy phân tích** trong thanh bên để áp dụng các giá trị đang chọn.
2. Xem số liệu chung và Top 5 trong tab Tổng quan.
3. Mở tab Bản đồ để bật/tắt lớp, xem Legend và kiểm tra phân bố không gian.
4. Mở tab Ứng viên để lọc theo điểm, xem tọa độ và tải CSV.
5. Nếu ứng dụng báo không có ứng viên, điều chỉnh bán kính vùng cầu, bán kính cạnh tranh hoặc khoảng cách lưới rồi chạy lại.

Kết quả là công cụ hỗ trợ sàng lọc theo dữ liệu không gian. Trước quyết định kinh doanh thực tế vẫn cần khảo sát giá thuê, lưu lượng khách, chỗ đỗ xe và điều kiện mặt bằng.
