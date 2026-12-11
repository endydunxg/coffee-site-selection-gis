# Coffee Site Selection GIS

## 1. Tổng quan kiến trúc và quy trình phân tích

Đây là hệ thống GIS hỗ trợ tìm vị trí mở quán cà phê tối ưu cho sinh viên tại khu vực mẫu Quận Cầu Giấy, Hà Nội. Ứng dụng Streamlit có các tab tổng quan, bản đồ, lưới ứng viên và phương pháp; cho phép chỉnh tham số, trọng số chấm điểm, lọc/xuất kết quả CSV và GeoJSON. Kiến trúc kết hợp Plugin / Registry Pattern và pipeline tuần tự: CRS Projection -> Buffer/Intersect -> Difference -> Point in Polygon & Spatial Join.

## 2. Cấu trúc thư mục

```text
coffee-site-selection-gis/
├── app.py                         # Dashboard Streamlit, lọc và xuất kết quả
├── requirements.txt               # Danh sách thư viện Python cần cài
├── .gitignore                     # Các file/thư mục không đưa vào Git
├── README.md                      # Tài liệu dự án và quy trình cộng tác
├── core/
│   ├── __init__.py                # Khai báo package lõi
│   ├── base_layer.py              # Hợp đồng trừu tượng GISPlugin
│   ├── crs_utils.py               # Chuyển đổi an toàn EPSG:4326/32648
│   ├── pipeline.py                # Điều phối plugin và context trạng thái
│   └── map_visualizer.py          # Vẽ các lớp dữ liệu và LayerControl
├── plugins/
│   ├── __init__.py                # Auto-discovery và sắp xếp plugin theo order
│   ├── mod1_data_loader.py        # Nạp GeoJSON mẫu hoặc dữ liệu OSMnx
│   ├── mod2_demand_buffer.py      # Buffer trường/KTX, đường và Intersect
│   ├── mod3_competitor_diff.py    # Buffer đối thủ và Difference vùng tiềm năng
│   └── mod4_scoring_sjoin.py      # Sinh lưới, đếm lân cận và Top 5
└── data/
    ├── boundary.geojson           # Ranh giới nghiên cứu Cầu Giấy
    ├── schools.geojson            # 8 điểm trường/KTX mẫu
    ├── roads.geojson              # Các trục đường chính mẫu
    ├── competitors.geojson        # 15 quán cà phê cạnh tranh mẫu
    └── amenities.geojson          # 15 tiện ích phục vụ chấm điểm
```

## Chức năng giao diện

- **Tổng quan:** thống kê khu vực, số ứng viên và Top 5; tải danh sách đề xuất dạng CSV hoặc GeoJSON.
- **Bản đồ:** bật/tắt các lớp trường học, quán hiện hữu, tiện ích, vùng cầu, vùng tiềm năng, đường và lưới ứng viên.
- **Ứng viên:** lọc theo điểm tối thiểu, sắp xếp theo điểm và tải kết quả đã lọc dạng CSV có tọa độ.
- **Thiết lập:** điều chỉnh bán kính phân tích, độ thưa lưới và trọng số trường học/tiện ích trước khi chạy lại.
- **Dữ liệu & phương pháp:** xem số lượng dữ liệu đầu vào và các bước tính điểm.

Điểm ứng viên được tính theo công thức `số trường học/KTX × trọng số trường học + số tiện ích × trọng số tiện ích` trong bán kính lân cận đã chọn. Kết quả phụ thuộc vào dữ liệu mẫu hoặc dữ liệu OpenStreetMap được tải tại thời điểm chạy.

## 3. Cài đặt và chạy

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

macOS/Linux:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Ứng dụng chạy bằng dữ liệu mẫu không cần mạng. Nếu bật OSMnx nhưng mạng/API lỗi, hệ thống thông báo và dùng lại dữ liệu mẫu.

## 4. Phân công và quy trình Git

| Thành viên | Nhánh | Phạm vi file được phép sửa |
|---|---|---|
| Nguyễn Đức Minh | `feat/core-and-data` | `core/*`, `data/*`, `requirements.txt`, `.gitignore` |
| Ngô Đức Dũng | `feat/spatial-analysis` | `plugins/mod2_demand_buffer.py`, `plugins/mod3_competitor_diff.py` |
| Vũ Minh Thành | `feat/scoring-and-map` | `plugins/mod4_scoring_sjoin.py`, `core/map_visualizer.py`, `app.py` |

`plugins/__init__.py`, `plugins/mod1_data_loader.py` và `README.md` cần được nhóm thống nhất trước khi sửa. Mỗi thành viên đồng bộ `main`, tạo nhánh, chỉ stage file được giao:

```bash
git checkout main
git pull origin main
git checkout -b feat/core-and-data
git add core/ data/ requirements.txt .gitignore
git commit -m "feat: them core va du lieu mau"
git push -u origin feat/core-and-data
```

Với `feat/spatial-analysis`, dùng `git add plugins/mod2_demand_buffer.py plugins/mod3_competitor_diff.py`; với `feat/scoring-and-map`, dùng `git add plugins/mod4_scoring_sjoin.py core/map_visualizer.py app.py`. Cả hai đều phải chạy `git checkout main`, `git pull origin main` trước khi tạo nhánh và push.

Sau khi push, vào GitHub chọn **Compare & pull request**, đặt nhánh đích là `main`, mô tả thay đổi, chờ review, xử lý góp ý và chỉ merge Pull Request sau khi kiểm thử đạt.

## 5. Quy ước kỹ thuật bắt buộc

- GeoJSON và dữ liệu đưa lên Folium luôn ở EPSG:4326.
- Buffer, khoảng cách, diện tích và sinh lưới thực hiện ở EPSG:32648 rồi đổi ngược về EPSG:4326.
- Mọi `process()` dùng `.copy()` trước khi biến đổi.
- Widget có key duy nhất theo module: `m1_`, `m2_`, `m3_`, `m4_`.
- Không commit shapefile nhị phân; dùng `.geojson` trong `data/`.

## 6. Thêm tiêu chí phân tích bằng Plugin

Tạo file `plugins/mod5_green_space.py`, kế thừa `GISPlugin`, khai báo `name` và `order`; auto-discovery sẽ tự nạp file:

```python
from core.base_layer import GISPlugin

class GreenSpacePlugin(GISPlugin):
    name = "5. Không gian xanh"
    order = 5

    def render_controls(self, context):
        import streamlit as st
        return {"radius": st.slider("Bán kính cây xanh", 50, 500, 200, key="m5_radius")}

    def process(self, context, params):
        state = dict(context)
        # Luôn copy GeoDataFrame và xử lý đo đạc ở EPSG:32648.
        state["green_score"] = "kết quả mới"
        return state
```

Plugin mới phải trả về context tiếp theo, dùng key riêng và trả hình học về EPSG:4326.
