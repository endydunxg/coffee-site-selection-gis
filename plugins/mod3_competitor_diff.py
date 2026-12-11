import geopandas as gpd
from shapely.ops import unary_union
from core.base_layer import GISPlugin
from core.crs_utils import to_metric, from_metric


class CompetitorDifferencePlugin(GISPlugin):
    name = "3. Cạnh tranh"
    order = 3

    def render_controls(self, context):
        import streamlit as st
        st.markdown("#### 3 · Mức cạnh tranh")
        return {"competitor_buffer": st.slider("Bán kính tránh quán hiện hữu (m)", 50, 500, 180, 10, key="m3_competitor_buffer")}

    def process(self, context, params):
        state = dict(context)
        demand = to_metric(context["demand_area"].copy())
        competitors = to_metric(context["competitors"].copy())
        blocked = unary_union(competitors.geometry.buffer(params["competitor_buffer"]))
        potential = demand.geometry.iloc[0].difference(blocked)
        state["potential_area"] = from_metric(gpd.GeoDataFrame({"kind": ["potential"]}, geometry=[potential], crs="EPSG:32648"))
        return state

