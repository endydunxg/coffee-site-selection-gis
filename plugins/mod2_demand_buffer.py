import geopandas as gpd
from shapely.ops import unary_union
from core.base_layer import GISPlugin
from core.crs_utils import to_metric, from_metric


class DemandBufferPlugin(GISPlugin):
    name = "2. Vùng cầu"
    order = 2

    def render_controls(self, context):
        import streamlit as st
        st.markdown("#### 2 · Nhu cầu & tiếp cận")
        return {"school_buffer": st.slider("Bán kính trường/KTX (m)", 200, 1200, 600, 50, key="m2_school_buffer"),
                "road_buffer": st.slider("Bán kính trục đường (m)", 50, 500, 180, 10, key="m2_road_buffer")}

    def process(self, context, params):
        state = dict(context)
        schools = to_metric(context["schools"].copy())
        roads = to_metric(context["roads"].copy())
        school_area = unary_union(schools.geometry.buffer(params["school_buffer"]))
        road_area = unary_union(roads.geometry.buffer(params["road_buffer"]))
        boundary = to_metric(context["boundary"].copy()).geometry.iloc[0]
        demand = school_area.union(road_area).intersection(boundary)
        state["demand_area"] = from_metric(gpd.GeoDataFrame({"kind": ["demand"]}, geometry=[demand], crs="EPSG:32648"))
        return state

