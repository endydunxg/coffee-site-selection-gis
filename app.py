import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from core.crs_utils import to_metric
from core.map_visualizer import build_map
from core.pipeline import GISPipeline
from plugins import discover_plugins


st.set_page_config(
    page_title="Coffee Site Selection GIS",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(
    """
    <style>
    .stApp { background: #f5f7fa; }
    .block-container { padding-top: 1.8rem; padding-bottom: 2.5rem; }
    section[data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid #e6eaf0; }
    div[data-testid="stMetric"] {
        background: #ffffff; border: 1px solid #e6eaf0; padding: 1rem 1.1rem;
        border-radius: 14px; box-shadow: 0 2px 8px rgba(25, 42, 70, .04);
    }
    div.stButton > button[kind="primary"] { border-radius: 10px; font-weight: 650; }
    div[data-testid="stTabs"] button { font-weight: 600; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("☕ Tìm vị trí mở quán cà phê")
st.caption("Phân tích cơ hội kinh doanh quanh trường học, trục đường và tiện ích tại Cầu Giấy, Hà Nội.")

pipeline = GISPipeline(discover_plugins())
with st.sidebar:
    st.header("Thiết lập phân tích")
    st.caption("Điều chỉnh tiêu chí rồi chạy để cập nhật bản đồ và bảng xếp hạng.")
    with st.form("analysis_settings"):
        controls = pipeline.render_controls({})
        run_clicked = st.form_submit_button("Chạy phân tích", type="primary", use_container_width=True)

if run_clicked or "result" not in st.session_state:
    try:
        with st.spinner("Đang phân tích dữ liệu không gian…"):
            st.session_state.result = pipeline.run({}, controls)
            st.session_state.analysis_controls = controls
    except Exception as exc:
        st.error("Không thể hoàn tất phân tích. Kiểm tra tham số hoặc dữ liệu đầu vào rồi thử lại.")
        with st.expander("Chi tiết lỗi"):
            st.exception(exc)

result = st.session_state.get("result", {})
if not result:
    st.info("Điều chỉnh tham số ở thanh bên rồi chọn **Chạy phân tích**.")
    st.stop()

if result.get("osm_warning"):
    st.warning(result["osm_warning"])

boundary = result.get("boundary")
schools = result.get("schools")
top5 = result.get("top5")
candidates = result.get("candidate_points")
competitors = result.get("competitors")
amenities = result.get("amenities")

boundary_area_ha = 0.0
if boundary is not None and not boundary.empty:
    boundary_area_ha = float(to_metric(boundary).geometry.area.sum() / 10_000)
candidate_count = 0 if candidates is None else len(candidates)
top_score = 0
if top5 is not None and not top5.empty and "score" in top5:
    top_score = int(top5.iloc[0]["score"])

metric_cols = st.columns(4)
metric_cols[0].metric("Khu vực nghiên cứu", f"{boundary_area_ha:,.1f} ha")
metric_cols[1].metric("Điểm ứng viên", f"{candidate_count:,}")
metric_cols[2].metric("Trường học / KTX", f"{0 if schools is None else len(schools):,}")
metric_cols[3].metric("Điểm cao nhất", f"{top_score:,}")

saved_controls = st.session_state.get("analysis_controls", {})
control_summary = []
for plugin_name, parameters in saved_controls.items():
    if isinstance(parameters, dict):
        control_summary.extend(f"{key}: {value}" for key, value in parameters.items())
if control_summary:
    st.caption("Tham số lần chạy gần nhất · " + "  •  ".join(control_summary))

overview_tab, map_tab, candidates_tab, data_tab = st.tabs(
    ["Tổng quan", "Bản đồ", "Ứng viên", "Dữ liệu & phương pháp"]
)

with overview_tab:
    st.subheader("Các vị trí được đề xuất")
    if top5 is not None and not top5.empty:
        display_top = top5.drop(columns="geometry", errors="ignore").copy()
        st.dataframe(display_top, use_container_width=True, hide_index=True)
        csv_top = display_top.to_csv(index=False).encode("utf-8-sig")
        geojson_top = top5.to_json().encode("utf-8")
        download_cols = st.columns([1, 1, 5])
        download_cols[0].download_button(
            "Tải Top 5 CSV", data=csv_top, file_name="top-5-vi-tri-ca-phe.csv",
            mime="text/csv", use_container_width=True,
        )
        download_cols[1].download_button(
            "Tải Top 5 GeoJSON", data=geojson_top, file_name="top-5-vi-tri-ca-phe.geojson",
            mime="application/geo+json", use_container_width=True,
        )
    else:
        st.info("Chưa có điểm ứng viên trong vùng tiềm năng. Hãy thử tăng bán kính vùng cầu hoặc giảm khoảng cách lưới.")

    st.markdown(
        "**Cách đọc điểm:** mỗi vị trí được xếp hạng theo số trường học/KTX và tiện ích trong bán kính đã chọn. "
        "Các vị trí nằm ngoài vùng cầu hoặc quá gần quán hiện hữu đã được loại khỏi danh sách."
    )

with map_tab:
    st.subheader("Bản đồ khu vực phân tích")
    st.caption("Bật hoặc tắt từng lớp bằng bảng điều khiển ở góc bản đồ; lớp điểm ứng viên được ẩn ban đầu để bản đồ dễ đọc.")
    st_folium(build_map(result), width=None, height=680, use_container_width=True, returned_objects=[])

with candidates_tab:
    st.subheader("Khám phá lưới vị trí")
    if candidates is None or candidates.empty:
        st.info("Chưa sinh được ứng viên. Điều chỉnh tham số vùng cầu hoặc khoảng cách lưới rồi chạy lại.")
    else:
        score_options = sorted(int(score) for score in candidates["score"].dropna().unique())
        min_score = st.selectbox(
            "Điểm tối thiểu", options=score_options, index=0,
            help="Chỉ hiển thị ứng viên có tổng điểm bằng hoặc cao hơn mức này.",
        )
        filtered = candidates[candidates["score"] >= min_score].copy()
        row_limit = st.slider(
            "Số dòng hiển thị", min_value=1, max_value=min(100, len(filtered)),
            value=min(20, len(filtered)),
        )
        filtered = filtered.sort_values(["score", "school_count", "amenity_count"], ascending=False)
        shown = filtered.head(row_limit).copy()
        table = shown.drop(columns="geometry", errors="ignore").copy()
        table["longitude"] = shown.geometry.x.values
        table["latitude"] = shown.geometry.y.values
        st.caption(f"Có {len(filtered):,} ứng viên đạt ngưỡng điểm; đang hiển thị {len(shown):,} vị trí.")
        st.dataframe(table, use_container_width=True, hide_index=True)
        csv_candidates = filtered.drop(columns="geometry", errors="ignore").copy()
        csv_candidates["longitude"] = filtered.geometry.x.values
        csv_candidates["latitude"] = filtered.geometry.y.values
        st.download_button(
            "Tải danh sách đã lọc (CSV)", data=csv_candidates.to_csv(index=False).encode("utf-8-sig"),
            file_name="ung-vien-ca-phe-da-loc.csv", mime="text/csv",
        )

with data_tab:
    st.subheader("Dữ liệu đang sử dụng")
    source_rows = [
        {"Lớp dữ liệu": "Trường học / KTX", "Số đối tượng": 0 if schools is None else len(schools), "Vai trò": "Ước lượng nhu cầu sinh viên"},
        {"Lớp dữ liệu": "Quán cà phê hiện hữu", "Số đối tượng": 0 if competitors is None else len(competitors), "Vai trò": "Tạo vùng cần tránh cạnh tranh"},
        {"Lớp dữ liệu": "Tiện ích", "Số đối tượng": 0 if amenities is None else len(amenities), "Vai trò": "Đóng góp vào điểm hấp dẫn"},
        {"Lớp dữ liệu": "Trục đường", "Số đối tượng": 0 if result.get("roads") is None else len(result["roads"]), "Vai trò": "Mở rộng vùng tiếp cận"},
    ]
    st.dataframe(pd.DataFrame(source_rows), use_container_width=True, hide_index=True)
    st.markdown(
        "#### Quy trình chấm điểm\n"
        "1. Tạo vùng cầu quanh trường học/KTX và trục đường, giới hạn trong ranh giới nghiên cứu.\n"
        "2. Loại các khu vực nằm trong vùng đệm quanh quán hiện hữu.\n"
        "3. Sinh lưới điểm trong vùng còn lại; đếm trường học/KTX và tiện ích trong bán kính lân cận.\n"
        "4. Tính điểm theo trọng số đã chọn ở thanh bên và xếp hạng vị trí."
    )
    st.info("Dữ liệu GeoJSON mẫu phục vụ phân tích minh họa tại Cầu Giấy. Bật tùy chọn OpenStreetMap để thử tải bổ sung quán cà phê hiện có.")
