from pathlib import Path
import geopandas as gpd
from core.base_layer import GISPlugin
from core.crs_utils import ensure_wgs84


class DataLoaderPlugin(GISPlugin):
    name = "1. Nạp dữ liệu"
    order = 1

    def render_controls(self, context):
        try:
            import streamlit as st
            st.markdown("#### 1 · Dữ liệu")
            st.caption("Dữ liệu lưu sẵn chạy offline; có thể cập nhật quán từ OpenStreetMap khi chạy.")
            return {"use_osm": st.checkbox("Cập nhật quán từ OSM", value=False, key="m1_use_osm")}
        except ImportError:
            return {"use_osm": False}

    def process(self, context, params):
        data_dir = Path(__file__).resolve().parents[1] / "data"
        state = dict(context)
        for key in ("boundary", "schools", "roads", "competitors", "amenities"):
            state[key] = ensure_wgs84(gpd.read_file(data_dir / f"{key}.geojson"))
        if params.get("use_osm"):
            try:
                from plugins.osm_data import _merge_named_nearby, _points, _query
                polygon = state["boundary"].to_crs("EPSG:4326").geometry.iloc[0]
                osm = _merge_named_nearby(_points(_query(polygon, {"amenity": "cafe"}), "cafe"))
                if not osm.empty:
                    state["competitors"] = ensure_wgs84(osm)
                else:
                    state["osm_warning"] = "OSM không trả về quán cà phê; đang giữ dữ liệu GeoJSON cũ trong data/competitors.geojson."
            except Exception as exc:
                state["osm_warning"] = f"Không tải được OSM; đang giữ dữ liệu GeoJSON cũ trong data/competitors.geojson. Chi tiết: {exc}"
        return state

