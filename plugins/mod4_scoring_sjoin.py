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
        st.markdown("#### 4 · Chấm điểm")
        return {"grid_spacing": st.slider("Khoảng cách lưới ứng viên (m)", 50, 300, 100, 10, key="m4_grid_spacing"),
                "nearby_radius": st.slider("Bán kính tiện ích lân cận (m)", 100, 1000, 400, 50, key="m4_nearby_radius"),
                "school_weight": st.slider("Trọng số trường học / KTX", 0, 10, 4, key="m4_school_weight",
                                            help="Điểm cộng cho mỗi trường học hoặc ký túc xá lân cận."),
                "amenity_weight": st.slider("Trọng số tiện ích", 0, 10, 2, key="m4_amenity_weight",
                                             help="Điểm cộng cho mỗi tiện ích lân cận.")}

    def process(self, context, params):
        state = dict(context)
        area = to_metric(context["potential_area"].copy()).geometry.iloc[0]
        points = []
        if not area.is_empty and area.area > 0:
            minx, miny, maxx, maxy = area.bounds
            step = params["grid_spacing"]
            points = [Point(x, y) for x in np.arange(minx, maxx + step, step)
                      for y in np.arange(miny, maxy + step, step) if area.contains(Point(x, y))]
        candidates = gpd.GeoDataFrame({"candidate_id": range(len(points))}, geometry=points, crs="EPSG:32648")
        if candidates.empty:
            state["candidate_points"] = from_metric(candidates)
            state["top5"] = from_metric(candidates)
            return state
        schools = to_metric(context["schools"].copy())
        amenities = to_metric(context["amenities"].copy())
        radius = params["nearby_radius"]
        candidates["school_count"] = candidates.geometry.apply(lambda p: int((schools.distance(p) <= radius).sum()))
        candidates["amenity_count"] = candidates.geometry.apply(lambda p: int((amenities.distance(p) <= radius).sum()))
        candidates["score"] = (candidates["school_count"] * params["school_weight"]
                                + candidates["amenity_count"] * params["amenity_weight"])
        top = candidates.sort_values(["score", "school_count", "amenity_count"], ascending=False).head(5).copy()
        top["name"] = top.apply(lambda row: f"Ứng viên {int(row.candidate_id) + 1}", axis=1)
        state["candidate_points"] = from_metric(candidates)
        state["top5"] = from_metric(top)
        return state

