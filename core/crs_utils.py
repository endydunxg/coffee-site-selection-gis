import geopandas as gpd

WGS84 = "EPSG:4326"
UTM48N = "EPSG:32648"


def ensure_wgs84(gdf):
    """Trả bản sao GeoDataFrame ở EPSG:4326."""
    result = gdf.copy()
    if result.crs is None:
        result = result.set_crs(WGS84)
    elif str(result.crs).upper() != WGS84:
        result = result.to_crs(WGS84)
    return result


def to_metric(gdf):
    """Trả bản sao ở UTM Zone 48N để đo đạc theo mét."""
    result = gdf.copy()
    if result.crs is None:
        result = result.set_crs(WGS84)
    return result.to_crs(UTM48N)


def from_metric(gdf):
    """Chuyển kết quả đo đạc về WGS84 trước khi đưa ra ngoài."""
    return ensure_wgs84(gdf)

