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
            st.caption("Dùng dữ liệu mẫu hoặc tải thêm quán cà phê từ OpenStreetMap.")
            return {"use_osm": st.checkbox("Tải bổ sung từ OpenStreetMap", value=False, key="m1_use_osm")}
        except ImportError:
            return {"use_osm": False}

    def process(self, context, params):
        data_dir = Path(__file__).resolve().parents[1] / "data"
        state = dict(context)
        for key in ("boundary", "schools", "roads", "competitors", "amenities"):
            state[key] = ensure_wgs84(gpd.read_file(data_dir / f"{key}.geojson"))
        if params.get("use_osm"):
            try:
                import osmnx as ox
                polygon = state["boundary"].to_crs("EPSG:4326").geometry.iloc[0]
                tags = {"amenity": "cafe"}
                osm = ox.features_from_polygon(polygon, tags)
                if not osm.empty:
                    osm = osm[osm.geometry.geom_type == "Point"][["geometry"]].copy()
                    osm["name"] = "OSM cafe"
                    state["competitors"] = ensure_wgs84(gpd.GeoDataFrame(osm, geometry="geometry", crs="EPSG:4326"))
            except Exception as exc:
                state["osm_warning"] = f"Không tải được OSM, dùng dữ liệu mẫu: {exc}"
        return state

