"""Giao diện Streamlit cho hệ thống lựa chọn vị trí quán cà phê."""

import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from core.crs_utils import to_metric
from core.map_visualizer import build_legend_html, build_map
from core.pipeline import GISPipeline
from plugins import discover_plugins


st.set_page_config(
    page_title="Coffee Site Selection GIS",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="expanded",
)
theme_mode = st.sidebar.selectbox("🎨 Giao diện", ["Sáng", "Tối"], key="theme_mode")
if theme_mode == "Tối":
    theme_css = """
    <style>
    .stApp { background: #111827 !important; color: #f9fafb !important; }
    section[data-testid="stSidebar"] { background: #1f2937 !important; border-color: #374151 !important; }
    .project-title { color: #f9fafb !important; }
    .project-subtitle { color: #cbd5e1 !important; }
    div[data-testid="stMetric"] { background: #1f2937 !important; border-color: #374151 !important; }
    div[data-testid="stMetricLabel"], div[data-testid="stMetricValue"] { color: #f9fafb !important; }
    </style>
    """
else:
    theme_css = """
    <style>
    .stApp { background: #f5f7fa !important; color: #16324f !important; }
    section[data-testid="stSidebar"] { background: #ffffff !important; border-color: #e5e7eb !important; }
    .project-title { color: #16324f !important; }
    .project-subtitle { color: #64748b !important; }
    div[data-testid="stMetric"] { background: #ffffff !important; border-color: #e5e7eb !important; }
    </style>
    """
st.markdown(theme_css, unsafe_allow_html=True)

st.markdown(
    """
    <style>
    .stApp { background: #f5f7fa; }
    .block-container { max-width: 1500px; padding-top: 2rem; padding-bottom: 3rem; }
    section[data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid #e5e7eb; }
    .project-kicker { color: #15803d; font-size: .78rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; margin-bottom: .2rem; }
    .project-title { color: #16324f; font-size: 2.35rem; font-weight: 750; line-height: 1.15; margin: 0; }
    .project-subtitle { color: #64748b; font-size: 1rem; margin: .45rem 0 1.2rem; }
    div[data-testid="stMetric"] { background: white; border: 1px solid #e5e7eb; border-radius: 14px; padding: 1rem; box-shadow: 0 2px 8px rgba(15, 23, 42, .04); }
    [data-testid="stMetricValue"] { color: #166534; }
    div.stButton > button[kind="primary"] { border-radius: 10px; font-weight: 700; }
    div[data-testid="stTabs"] button { font-weight: 650; }
    </style>
    """,
    unsafe_allow_html=True,
)


def dataframe_without_geometry(dataframe):
    """Loại hình học trước khi hiển thị bảng thuộc tính."""
    return dataframe.drop(columns="geometry", errors="ignore").copy()


def add_coordinates(dataframe):
    """Thêm kinh độ, vĩ độ để người dùng có thể tra cứu vị trí."""
    table = dataframe_without_geometry(dataframe)
    table["Kinh độ"] = dataframe.geometry.x.values
    table["Vĩ độ"] = dataframe.geometry.y.values
    return table


def rename_result_columns(dataframe):
    """Đổi tên các trường kỹ thuật sang tên dễ hiểu trên giao diện."""
    names = {
        "candidate_id": "Mã ứng viên",
        "name": "Vị trí đề xuất",
        "school_count": "Trường học/KTX lân cận",
        "amenity_count": "Tiện ích lân cận",
        "score": "Điểm tổng",
    }
    return dataframe_without_geometry(dataframe).rename(columns=names)


def show_empty_state():
    """Hướng dẫn thao tác khi chưa có kết quả phân tích."""
    st.info("Điều chỉnh tham số trong thanh bên rồi bấm **Chạy phân tích** để bắt đầu.")
    first, second, third = st.columns(3)
    first.markdown("### 1. Thiết lập\nChọn bán kính trường học, đường và khu vực tránh cạnh tranh.")
    second.markdown("### 2. Phân tích\nHệ thống lọc vùng tiềm năng và sinh các điểm ứng viên.")
    third.markdown("### 3. Ra quyết định\nXem bản đồ, bảng xếp hạng và tải kết quả.")


st.markdown('<div class="project-kicker">ĐỒ ÁN CUỐI KỲ · GIS</div>', unsafe_allow_html=True)
st.markdown('<h1 class="project-title">Tìm vị trí mở quán cà phê</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="project-subtitle">Phân tích không gian hỗ trợ lựa chọn địa điểm phù hợp cho sinh viên tại Cầu Giấy, Hà Nội.</p>',
    unsafe_allow_html=True,
)

pipeline = GISPipeline(discover_plugins())
with st.sidebar:
    st.header("⚙️ Thiết lập phân tích")
    st.caption("Điều chỉnh tham số rồi chạy lại để cập nhật bản đồ và kết quả.")
    with st.form("analysis_settings"):
        controls = pipeline.render_controls({})
        run_clicked = st.form_submit_button("🚀 Chạy phân tích", type="primary", use_container_width=True)
    st.divider()
    st.markdown("**Quy trình:** dữ liệu → vùng nhu cầu → loại cạnh tranh → chấm điểm")
    st.caption("Dữ liệu mặc định là GeoJSON mẫu. Có thể bật OpenStreetMap trong nhóm nạp dữ liệu.")

if run_clicked or "result" not in st.session_state:
    try:
        with st.spinner("Đang phân tích dữ liệu không gian..."):
            st.session_state.result = pipeline.run({}, controls)
            st.session_state.analysis_controls = controls
    except Exception as exc:
        st.error("Không thể hoàn tất phân tích. Vui lòng kiểm tra dữ liệu hoặc tham số đầu vào.")
        with st.expander("Chi tiết lỗi"):
            st.exception(exc)

result = st.session_state.get("result", {})
if not result:
    show_empty_state()
    st.stop()

if result.get("osm_warning"):
    st.warning(result["osm_warning"])

boundary = result.get("boundary")
schools = result.get("schools")
roads = result.get("roads")
competitors = result.get("competitors")
amenities = result.get("amenities")
top5 = result.get("top5")
candidates = result.get("candidate_points")

area_hectares = 0.0
if boundary is not None and not boundary.empty:
    area_hectares = float(to_metric(boundary).geometry.area.sum() / 10_000)
candidate_count = 0 if candidates is None else len(candidates)
top_score = int(top5.iloc[0]["score"]) if top5 is not None and not top5.empty else 0

metric_cols = st.columns(4)
metric_cols[0].metric("Diện tích nghiên cứu", f"{area_hectares:,.1f} ha")
metric_cols[1].metric("Điểm ứng viên", f"{candidate_count:,}")
metric_cols[2].metric("Trường học / KTX", f"{0 if schools is None else len(schools):,}")
metric_cols[3].metric("Điểm cao nhất", f"{top_score:,}")

saved_controls = st.session_state.get("analysis_controls", {})
parameters = []
for plugin_name, values in saved_controls.items():
    if isinstance(values, dict):
        parameters.extend(f"{key}: {value}" for key, value in values.items())
if parameters:
    st.caption("Tham số lần chạy gần nhất · " + "  •  ".join(parameters))

summary_tab, map_tab, candidates_tab, data_tab = st.tabs(
    ["📌 Tổng quan", "🗺️ Bản đồ", "📊 Ứng viên", "📚 Dữ liệu & phương pháp"],
    key="main_tabs", on_change="rerun",
)

with summary_tab:
    st.subheader("Top 5 vị trí được đề xuất")
    if top5 is not None and not top5.empty:
        top_table = rename_result_columns(top5)
        st.dataframe(top_table, use_container_width=True, hide_index=True)
        download_cols = st.columns([1, 1, 4])
        download_cols[0].download_button(
            "⬇️ Tải CSV", data=top_table.to_csv(index=False).encode("utf-8-sig"),
            file_name="top-5-vi-tri-ca-phe.csv", mime="text/csv", use_container_width=True,
        )
        download_cols[1].download_button(
            "⬇️ Tải GeoJSON", data=top5.to_json().encode("utf-8"),
            file_name="top-5-vi-tri-ca-phe.geojson", mime="application/geo+json", use_container_width=True,
        )
    else:
        st.info("Chưa có điểm ứng viên trong vùng tiềm năng. Hãy tăng bán kính vùng cầu hoặc giảm khoảng cách lưới.")
    st.markdown(
        "**Cách đọc kết quả:** điểm càng cao nghĩa là vị trí có nhiều trường học/KTX và tiện ích trong bán kính đã chọn, "
        "đồng thời nằm ngoài vùng tránh các quán cạnh tranh hiện hữu."
    )

with map_tab:
    st.subheader("Bản đồ phân tích không gian")
    st.caption("Bật hoặc tắt từng lớp bằng bảng điều khiển ở góc bản đồ. Điểm màu cam là các vị trí Top 5.")
    if map_tab.open:
        st_folium(build_map(result), width=None, height=700, use_container_width=True,
                  returned_objects=[], key="main_map")
        st.markdown(build_legend_html(dark=theme_mode == "Tối"), unsafe_allow_html=True)

with candidates_tab:
    st.subheader("Danh sách điểm ứng viên")
    if candidates is None or candidates.empty:
        st.info("Chưa sinh được ứng viên. Hãy điều chỉnh vùng cầu hoặc khoảng cách lưới rồi chạy lại.")
    else:
        score_options = sorted(int(score) for score in candidates["score"].dropna().unique())
        minimum_score = st.selectbox(
            "Lọc theo điểm tối thiểu", options=score_options, index=0,
            help="Chỉ hiển thị các ứng viên có điểm bằng hoặc cao hơn mức đã chọn.",
        )
        filtered = candidates[candidates["score"] >= minimum_score].copy()
        filtered = filtered.sort_values(["score", "school_count", "amenity_count"], ascending=False)
        if len(filtered) > 1:
            row_limit = st.slider("Số dòng hiển thị", 1, min(100, len(filtered)), min(20, len(filtered)))
        else:
            row_limit = len(filtered)
        shown = filtered.head(row_limit)
        st.caption(f"Có {len(filtered):,} ứng viên đạt ngưỡng; đang hiển thị {len(shown):,} vị trí.")
        st.dataframe(add_coordinates(shown), use_container_width=True, hide_index=True)
        export_table = add_coordinates(filtered)
        st.download_button(
            "⬇️ Tải danh sách ứng viên CSV", data=export_table.to_csv(index=False).encode("utf-8-sig"),
            file_name="ung-vien-ca-phe.csv", mime="text/csv",
        )

with data_tab:
    st.subheader("Các lớp dữ liệu đang sử dụng")
    source_rows = [
        {"Lớp dữ liệu": "Trường học / KTX", "Số đối tượng": 0 if schools is None else len(schools), "Vai trò": "Ước lượng nhu cầu sinh viên"},
        {"Lớp dữ liệu": "Quán cà phê hiện hữu", "Số đối tượng": 0 if competitors is None else len(competitors), "Vai trò": "Tạo vùng tránh cạnh tranh"},
        {"Lớp dữ liệu": "Tiện ích", "Số đối tượng": 0 if amenities is None else len(amenities), "Vai trò": "Đóng góp vào điểm hấp dẫn"},
        {"Lớp dữ liệu": "Trục đường", "Số đối tượng": 0 if roads is None else len(roads), "Vai trò": "Mở rộng vùng tiếp cận"},
    ]
    st.dataframe(pd.DataFrame(source_rows), use_container_width=True, hide_index=True)
    st.subheader("Quy trình tính toán")
    st.markdown(
        """
        1. Tạo vùng đệm quanh trường học/KTX và trục đường, giới hạn trong ranh giới nghiên cứu.
        2. Loại bỏ các khu vực nằm trong vùng đệm quanh quán cà phê hiện hữu.
        3. Sinh lưới điểm trong vùng còn lại và đếm trường học/KTX, tiện ích lân cận.
        4. Tính điểm và xếp hạng các vị trí ứng viên.

        **Điểm tổng = số trường học/KTX × 4 + số tiện ích × 2**

        Buffer, khoảng cách và diện tích được tính ở EPSG:32648; dữ liệu hiển thị trên bản đồ ở EPSG:4326.
        """
    )
    st.info("Đây là kết quả hỗ trợ ra quyết định dựa trên dữ liệu không gian, cần kết hợp khảo sát thực địa trước khi đầu tư.")

