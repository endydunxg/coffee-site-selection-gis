"""Shared OpenStreetMap download and normalization helpers."""

import geopandas as gpd
import osmnx as ox
import pandas as pd
from osmnx._errors import InsufficientResponseError
from shapely.geometry import Point

CRS = "EPSG:4326"


def _query(polygon, tags):
    try:
        return ox.features_from_polygon(polygon, tags)
    except InsufficientResponseError:
        return gpd.GeoDataFrame(geometry=[], crs=CRS)
    except (TimeoutError, ConnectionError, OSError) as exc:
        raise RuntimeError(f"Overpass request failed: {exc}") from exc
    except Exception as exc:
        # requests/urllib3 network exceptions are not all built-in ConnectionError subclasses.
        if exc.__class__.__module__.startswith(("requests.", "urllib3.")):
            raise RuntimeError(f"Overpass request failed: {exc}") from exc
        raise


def _points(frame, category):
    columns = [column for column in ("name", "highway", "amenity", "building", "office", "shop") if column in frame]
    rows = []
    for _, row in frame.iterrows():
        geom = row.geometry
        if geom is None or geom.is_empty:
            continue
        point = geom if isinstance(geom, Point) else geom.representative_point()
        values = {column: row[column] for column in columns if row[column] is not None}
        raw_name = values.get("name")
        values["name"] = str(raw_name).strip() if raw_name is not None and str(raw_name).strip() else None
        values["type"] = str(values.get("amenity", values.get("building", values.get("office", values.get("shop", category)))))
        values["geometry"] = point
        rows.append(values)
    return gpd.GeoDataFrame(rows, geometry="geometry", crs=frame.crs or CRS)


def _merge_named_nearby(frame, threshold=200):
    if frame.empty:
        return frame
    metric = frame.to_crs("EPSG:32648").copy()
    keep = []
    for idx, row in metric.iterrows():
        name = row.get("name")
        if name is None or not str(name).strip():
            keep.append(idx)
            continue
        earlier = [metric.loc[k] for k in keep
                   if pd.notna(metric.loc[k].get("name"))
                   and str(metric.loc[k, "name"]).strip()
                   and metric.loc[k, "name"] == name]
        if not any(row.geometry.distance(other.geometry) < threshold for other in earlier):
            keep.append(idx)
    return frame.loc[keep].reset_index(drop=True)


def fetch_osm_layers(boundary):
    """Fetch and return roads, schools, competitors, amenities within boundary."""
    boundary = boundary.copy()
    polygon = boundary.to_crs(CRS).geometry.iloc[0]
    roads_raw = _query(polygon, {"highway": ["primary", "secondary", "tertiary"]})
    roads = roads_raw[roads_raw.geometry.geom_type.isin(["LineString", "MultiLineString"])].copy()
    roads = roads[[c for c in ("name", "highway", "geometry") if c in roads]].to_crs(CRS)
    schools_raw = _query(polygon, {"amenity": ["university", "college"]})
    dorms_raw = _query(polygon, {"building": "dormitory"})
    schools = _merge_named_nearby(gpd.GeoDataFrame(pd.concat([_points(schools_raw, "school"), _points(dorms_raw, "dormitory")], ignore_index=True), geometry="geometry", crs=CRS), threshold=200)
    cafes = _points(_query(polygon, {"amenity": "cafe"}), "cafe")
    competitors = _merge_named_nearby(cafes, threshold=30)
    bus_stops = pd.concat([
        _points(_query(polygon, {"highway": "bus_stop"}), "bus_stop"),
        _points(_query(polygon, {"public_transport": "platform", "bus": "yes"}), "bus_stop"),
    ], ignore_index=True)
    amenity_frames = [bus_stops, _points(_query(polygon, {"amenity": "marketplace"}), "marketplace")]
    amenity_frames += [_points(_query(polygon, {"shop": value}), value) for value in ("supermarket", "convenience")]
    amenity_frames.append(_points(_query(polygon, {"office": True}), "office"))
    amenities = _merge_named_nearby(gpd.GeoDataFrame(pd.concat(amenity_frames, ignore_index=True), geometry="geometry", crs=CRS), threshold=30)
    return {"roads": roads, "schools": schools, "competitors": competitors, "amenities": amenities}
