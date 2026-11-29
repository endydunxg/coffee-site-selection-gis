import numpy as np
import geopandas as gpd
from shapely.geometry import Point
from core.base_layer import GISPlugin
from core.crs_utils import to_metric, from_metric


class ScoringPlugin(GISPlugin):
    name = "4. Chấm điểm"
    order = 4

    def render_controls(self, context):
        import streamlit as st
        return {"grid_spacing": st.slider("Khoảng cách lưới ứng viên (m)", 50, 300, 100, 10, key="m4_grid_spacing"),
                "nearby_radius": st.slider("Bán kính tiện ích lân cận (m)", 100, 1000, 400, 50, key="m4_nearby_radius")}

    def process(self, context, params):
        state = dict(context)
        area = to_metric(context["potential_area"].copy()).geometry.iloc[0]
        minx, miny, maxx, maxy = area.bounds
        step = params["grid_spacing"]
        points = [Point(x, y) for x in np.arange(minx, maxx + step, step)
                  for y in np.arange(miny, maxy + step, step) if area.contains(Point(x, y))]
        candidates = gpd.GeoDataFrame({"candidate_id": range(len(points))}, geometry=points, crs="EPSG:32648")
        if candidates.empty:
            state["top5"] = from_metric(candidates)
            return state
        schools = to_metric(context["schools"].copy())
        amenities = to_metric(context["amenities"].copy())
        radius = params["nearby_radius"]
        candidates["school_count"] = candidates.geometry.apply(lambda p: int((schools.distance(p) <= radius).sum()))
        candidates["amenity_count"] = candidates.geometry.apply(lambda p: int((amenities.distance(p) <= radius).sum()))
        candidates["score"] = candidates["school_count"] * 4 + candidates["amenity_count"] * 2
        top = candidates.sort_values(["score", "school_count", "amenity_count"], ascending=False).head(5).copy()
        top["name"] = top.apply(lambda row: f"Ứng viên {int(row.candidate_id) + 1}", axis=1)
        state["candidate_points"] = from_metric(candidates)
        state["top5"] = from_metric(top)
        return state

