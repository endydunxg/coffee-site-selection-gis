import streamlit as st
from streamlit_folium import st_folium

from core.map_visualizer import build_map
from core.pipeline import GISPipeline
from plugins import discover_plugins

st.set_page_config(page_title="Coffee Site Selection GIS", layout="wide")
st.title("Hệ thống tìm vị trí mở quán cà phê tối ưu cho sinh viên")
st.caption("Phân tích mẫu khu vực Cầu Giấy, Hà Nội bằng Plugin / Registry Pattern")

pipeline = GISPipeline(discover_plugins())
with st.sidebar:
    st.header("Tham số phân tích")
    controls = pipeline.render_controls({})
if st.button("Chạy phân tích", type="primary", key="run_analysis") or "result" not in st.session_state:
    try:
        st.session_state.result = pipeline.run({}, controls)
    except Exception as exc:
        st.error(f"Không thể chạy pipeline: {exc}")

result = st.session_state.get("result", {})
if result:
    if result.get("osm_warning"):
        st.warning(result["osm_warning"])
    left, right = st.columns([1.7, 1])
    with left:
        st.subheader("Bản đồ phân tích")
        st_folium(build_map(result), width=None, height=650)
    with right:
        st.subheader("Top 5 vị trí tối ưu")
        top5 = result.get("top5")
        if top5 is not None and not top5.empty:
            display = top5.drop(columns="geometry", errors="ignore").copy()
            st.dataframe(display, use_container_width=True, hide_index=True)
        else:
            st.info("Chưa có điểm ứng viên trong vùng tiềm năng.")

