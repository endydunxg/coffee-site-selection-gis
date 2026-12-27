import numpy as np
import geopandas as gpd
from shapely import contains_xy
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
                "demand_radius": st.slider("Bán kính ảnh hưởng trường/KTX (m)", 400, 1600, 800, 100, key="m4_demand_radius"),
                "min_top_distance": st.slider("Khoảng cách tối thiểu Top 5 (m)", 100, 1000, 400, 50, key="m4_min_top_distance"),
                "demand_weight": st.slider("Trọng số nhu cầu", 0.0, 1.0, 0.40, 0.05, key="m4_demand_weight"),
                "amenity_weight": st.slider("Trọng số tiện ích", 0.0, 1.0, 0.20, 0.05, key="m4_amenity_weight"),
                "access_weight": st.slider("Trọng số tiếp cận", 0.0, 1.0, 0.15, 0.05, key="m4_access_weight"),
                "competition_weight": st.slider("Trọng số cạnh tranh", 0.0, 1.0, 0.25, 0.05, key="m4_competition_weight")}

    def process(self, context, params):
        state = dict(context)
        area = to_metric(context["potential_area"].copy()).geometry.iloc[0]
        step = params["grid_spacing"]
        points = []
        if not area.is_empty and area.area > 0:
            minx, miny, maxx, maxy = area.bounds
            xs = np.arange(np.ceil(minx / step) * step, maxx + step, step)
            ys = np.arange(np.ceil(miny / step) * step, maxy + step, step)
            xx, yy = np.meshgrid(xs, ys, indexing="ij")
            keep = contains_xy(area, xx, yy)
            points = list(zip(xx[keep], yy[keep]))
        candidates = gpd.GeoDataFrame({"candidate_id": range(len(points))},
                                      geometry=gpd.points_from_xy([p[0] for p in points], [p[1] for p in points]),
                                      crs="EPSG:32648")
        if candidates.empty:
            state["candidate_points"] = from_metric(candidates)
            state["top5"] = from_metric(candidates)
            return state
        xy = np.column_stack([candidates.geometry.x.to_numpy(), candidates.geometry.y.to_numpy()])
        schools = to_metric(context["schools"].copy())
        amenities = to_metric(context["amenities"].copy())
        competitors = to_metric(context["competitors"].copy())
        roads = to_metric(context["roads"].copy())
        def distances(gdf):
            if gdf.empty:
                return np.empty((len(xy), 0))
            coords = np.column_stack([gdf.geometry.x.to_numpy(), gdf.geometry.y.to_numpy()])
            return np.sqrt(((xy[:, None, :] - coords[None, :, :]) ** 2).sum(axis=2))
        def proximity(dist, radius, weights=None):
            vals = np.maximum(0.0, 1.0 - dist / radius)
            if weights is not None:
                vals *= weights[None, :]
            return vals.sum(axis=1)
        def norm(values):
            low, high = values.min(), values.max()
            return np.zeros_like(values) if high == low else (values - low) / (high - low)
        school_dist = distances(schools)
        amenity_dist = distances(amenities)
        competitor_dist = distances(competitors)
        road_dist = np.column_stack([roads.geometry.distance(p).to_numpy() for p in candidates.geometry]).min(axis=0) if not roads.empty else np.full(len(xy), np.inf)
        school_weights = schools["weight"].fillna(1).to_numpy(dtype=float) if "weight" in schools else np.ones(len(schools))
        demand_raw = proximity(school_dist, params["demand_radius"], school_weights)
        amenity_raw = proximity(amenity_dist, params["nearby_radius"])
        competition_raw = proximity(competitor_dist, params["nearby_radius"])
        candidates["demand_score"] = norm(demand_raw)
        candidates["amenity_score"] = norm(amenity_raw)
        candidates["competition_score"] = norm(competition_raw)
        candidates["access_score"] = np.maximum(0.0, 1.0 - road_dist / 300.0)
        candidates["school_count"] = (school_dist <= params["demand_radius"]).sum(axis=1).astype(int)
        candidates["amenity_count"] = (amenity_dist <= params["nearby_radius"]).sum(axis=1).astype(int)
        candidates["competitor_count"] = (competitor_dist <= params["nearby_radius"]).sum(axis=1).astype(int)
        candidates["road_distance"] = road_dist
        weights = np.array([params[k] for k in ("demand_weight", "amenity_weight", "access_weight", "competition_weight")], dtype=float)
        if weights.sum() == 0:
            state["weight_warning"] = "Tổng trọng số bằng 0; không thể tính điểm."
            candidates["score"] = 0.0
        else:
            weights /= weights.sum()
            candidates["score"] = 100 * (weights[0] * candidates["demand_score"] + weights[1] * candidates["amenity_score"] + weights[2] * candidates["access_score"] + weights[3] * (1 - candidates["competition_score"]))
        ranked = candidates.sort_values(["score", "geometry"], ascending=[False, True], kind="stable")
        min_distance = params["min_top_distance"]
        selected = []
        for idx, row in ranked.iterrows():
            if all(row.geometry.distance(candidates.loc[j, "geometry"]) >= min_distance for j in selected):
                selected.append(idx)
                if len(selected) == 5:
                    break
        top = candidates.loc[selected].copy()
        top["name"] = top.apply(lambda row: f"Ứng viên {int(row.candidate_id) + 1}", axis=1)
        state["candidate_points"] = from_metric(candidates)
        state["top5"] = from_metric(top)
        return state

