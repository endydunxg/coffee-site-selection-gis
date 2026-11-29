# Coffee Site Selection GIS

## 1. Tổng quan kiến trúc và quy trình phân tích

Đây là hệ thống GIS hỗ trợ tìm vị trí mở quán cà phê tối ưu cho sinh viên tại khu vực mẫu Quận Cầu Giấy, Hà Nội. Ứng dụng Streamlit có sidebar để chỉnh tham số và khu vực chính để xem bản đồ Folium cùng bảng Top 5.

Kiến trúc kết hợp **Plugin / Registry Pattern** và pipeline tuần tự. `core/` chứa hợp đồng plugin, xử lý CRS, điều phối trạng thái và hiển thị bản đồ; `plugins/` tự động phát hiện các lớp `GISPlugin` trong các file `mod*.py`.

Bốn bước GIS là: **CRS Projection** (WGS84 sang UTM 48N) -> **Buffer / Intersect** (vùng cầu quanh trường, KTX và đường chính) -> **Difference** (cắt vùng cạnh tranh khỏi vùng tiềm năng) -> **Point in Polygon & Spatial Join** (sinh lưới, đếm trường/tiện ích lân cận và xếp hạng).

## 2. Cấu trúc thư mục

`app.py` là giao diện; `core/` là lõi; `plugins/` là bốn module phân tích; `data/` chứa GeoJSON mẫu EPSG:4326. Dữ liệu gốc được đọc lại mỗi lần chạy và không bị sửa đè.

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

Ứng dụng chạy ngay bằng dữ liệu mẫu, không cần mạng. Có thể bật tùy chọn OSMnx để tải quán cà phê trực tiếp; nếu mạng/API lỗi, hệ thống thông báo và quay về dữ liệu mẫu.

## 4. Phân công và quy trình Git

| Thành viên | Phụ trách | Nhánh |
|---|---|---|
| Thành viên 1 | Core, CRS, dữ liệu mẫu | `feat/core-and-data` |
| Thành viên 2 | Buffer, Intersect, Difference | `feat/spatial-analysis` |
| Thành viên 3 | Scoring, bản đồ, Streamlit | `feat/scoring-and-map` |

```bash
git checkout -b feat/core-and-data
git add . && git commit -m "feat: them core va du lieu mau"
git push -u origin feat/core-and-data
```

Tương tự với hai nhánh còn lại: `git checkout -b feat/spatial-analysis` và `git checkout -b feat/scoring-and-map`. Tạo Pull Request từ từng nhánh vào `main` trên GitHub, review rồi merge.

## 5. Quy ước kỹ thuật bắt buộc

- GeoJSON và dữ liệu đưa lên Folium luôn ở EPSG:4326.
- Buffer, khoảng cách, diện tích và sinh lưới luôn thực hiện ở EPSG:32648 rồi đổi ngược về EPSG:4326.
- Mọi `process()` dùng `.copy()` trước khi biến đổi.
- Widget có key duy nhất theo module: `m1_`, `m2_`, `m3_`, `m4_`.
- Không commit shapefile nhị phân; dùng `.geojson` trong `data/`.

## 6. Thêm tiêu chí phân tích bằng Plugin

Tạo file mới, ví dụ `plugins/mod5_green_space.py`, kế thừa `GISPlugin`, khai báo `name` và `order`. Cơ chế auto-discovery sẽ tự nạp file:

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
        # Đọc state, luôn copy GeoDataFrame, xử lý ở EPSG:32648.
        state["green_score"] = "kết quả mới"
        return state
```

Plugin mới phải trả về context tiếp theo, dùng key riêng và bảo đảm kết quả hình học trả về EPSG:4326.
