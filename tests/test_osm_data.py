import geopandas as gpd
import pytest
import requests
from osmnx._errors import InsufficientResponseError
from shapely.geometry import Point, Polygon

from plugins import osm_data
from plugins.mod1_data_loader import DataLoaderPlugin


def test_query_returns_valid_osm_polygon_result(monkeypatch):
    expected = gpd.GeoDataFrame({"name": ["Cafe Real"]}, geometry=[Point(105.78, 21.03)], crs="EPSG:4326")
    monkeypatch.setattr(osm_data.ox, "features_from_polygon", lambda polygon, tags: expected)
    actual = osm_data._query(Polygon([(105.7, 21), (105.8, 21), (105.8, 21.1), (105.7, 21.1)]), {"amenity": "cafe"})
    assert actual.equals(expected)


def test_insufficient_response_produces_empty_layer(monkeypatch):
    def no_features(*args, **kwargs):
        raise InsufficientResponseError("No matching features")

    monkeypatch.setattr(osm_data.ox, "features_from_polygon", no_features)
    actual = osm_data._query(Polygon([(105.7, 21), (105.8, 21), (105.8, 21.1), (105.7, 21.1)]), {"amenity": "cafe"})
    assert actual.empty
    assert actual.crs.to_string() == "EPSG:4326"


def test_overpass_network_error_is_reported_not_replaced(monkeypatch):
    def network_failure(*args, **kwargs):
        raise requests.Timeout("Overpass timeout")

    monkeypatch.setattr(osm_data.ox, "features_from_polygon", network_failure)
    with pytest.raises(RuntimeError, match="Overpass request failed.*Overpass timeout"):
        osm_data._query(Polygon([(105.7, 21), (105.8, 21), (105.8, 21.1), (105.7, 21.1)]), {"amenity": "cafe"})


def test_polygon_representative_point_and_named_deduplication():
    polygon = Polygon([(0, 0), (0.001, 0), (0.001, 0.001), (0, 0.001)])
    source = gpd.GeoDataFrame(
        {"name": ["Cafe X", "Cafe X", "Cafe Y"], "amenity": ["cafe"] * 3},
        geometry=[polygon, Point(0.0006, 0.0005), polygon], crs="EPSG:4326",
    )
    normalized = osm_data._points(source, "cafe")
    assert normalized.geometry.iloc[0].geom_type == "Point"
    assert polygon.covers(normalized.geometry.iloc[0])
    deduplicated = osm_data._merge_named_nearby(normalized)
    assert len(deduplicated) == 2
    assert deduplicated.name.tolist().count("Cafe X") == 1
    assert "Cafe X" in deduplicated.name.values


def test_merge_rules_do_not_merge_unnamed_and_use_class_thresholds():
    frame = gpd.GeoDataFrame(
        {"name": [None, None, "School", "School", "Cafe", "Cafe", "Shop", "Shop"]},
        geometry=[Point(105.7, 21), Point(105.7001, 21), Point(105.71, 21), Point(105.711, 21),
                  Point(105.72, 21), Point(105.7202, 21), Point(105.73, 21), Point(105.7304, 21)],
        crs="EPSG:4326",
    )
    assert len(osm_data._merge_named_nearby(frame.iloc[:2], threshold=200)) == 2
    assert len(osm_data._merge_named_nearby(frame.iloc[2:4], threshold=200)) == 1
    assert len(osm_data._merge_named_nearby(frame.iloc[4:6], threshold=30)) == 1
    assert len(osm_data._merge_named_nearby(frame.iloc[6:8], threshold=30)) == 2


def test_overpass_error_is_not_replaced_with_fake_data(monkeypatch):
    def fail_query(*args, **kwargs):
        raise TimeoutError("Overpass timeout")

    monkeypatch.setattr(osm_data, "_query", fail_query)
    boundary = gpd.GeoDataFrame(geometry=[Polygon([(105.75, 21.02), (105.81, 21.02), (105.81, 21.06), (105.75, 21.06)])], crs="EPSG:4326")
    with pytest.raises(TimeoutError, match="Overpass timeout"):
        osm_data.fetch_osm_layers(boundary)


def test_app_keeps_sample_and_reports_osm_failure(monkeypatch):
    def fail_query(*args, **kwargs):
        raise TimeoutError("Overpass timeout")

    monkeypatch.setattr(osm_data, "_query", fail_query)
    result = DataLoaderPlugin().process({}, {"use_osm": True})
    assert len(result["competitors"]) == 15
    assert "Overpass timeout" in result["osm_warning"]
