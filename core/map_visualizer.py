import folium
from html import escape


def _add_points(m, gdf, layer_name, color, popup_fields=(), radius=5, show=True):
    if gdf is None or gdf.empty:
        return
    group = folium.FeatureGroup(name=layer_name, show=show)
    for _, row in gdf.iterrows():
        popup = "<br>".join(
            f"<b>{escape(str(field))}</b>: {escape(str(row.get(field, '')))}"
            for field in popup_fields if field in row.index
        )
        folium.CircleMarker(
            location=[row.geometry.y, row.geometry.x], radius=radius, color=color,
            fill=True, fill_opacity=0.85, popup=popup or None,
        ).add_to(group)
    group.add_to(m)


def build_map(context, center=(21.0368, 105.7829)):
    m = folium.Map(location=center, zoom_start=14, tiles="OpenStreetMap")
    boundary = context.get("boundary")
    if boundary is not None and not boundary.empty:
        folium.GeoJson(boundary.__geo_interface__, name="Ranh giới nghiên cứu", style_function=lambda _: {
            "color": "#263238", "weight": 2, "fillColor": "#eceff1", "fillOpacity": 0.12,
        }).add_to(m)
    for key, title, color in (("schools", "Trường học / KTX", "#1565c0"),
                              ("competitors", "Quán cạnh tranh", "#c62828"),
                              ("amenities", "Tiện ích", "#6a1b9a"),
                              ("top5", "Top 5 điểm tối ưu", "#ff8f00")):
        _add_points(m, context.get(key), title, color, ("name", "score", "school_count", "amenity_count"),
                    radius=7 if key == "top5" else 5)
    _add_points(m, context.get("candidate_points"), "Lưới ứng viên (ẩn ban đầu)", "#00897b",
                ("candidate_id", "score", "school_count", "amenity_count"), radius=3, show=False)
    for key, title, color in (("demand_area", "Vùng cầu", "#42a5f5"),
                              ("potential_area", "Vùng tiềm năng", "#66bb6a")):
        layer = context.get(key)
        if layer is not None and not layer.empty:
            folium.GeoJson(layer.__geo_interface__, name=title, style_function=lambda _, c=color: {
                "color": c, "fillColor": c, "weight": 1, "fillOpacity": 0.22,
            }).add_to(m)
    roads = context.get("roads")
    if roads is not None and not roads.empty:
        folium.GeoJson(roads.__geo_interface__, name="Trục đường chính", style_function=lambda _: {
            "color": "#795548", "weight": 3,
        }).add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    if boundary is not None and not boundary.empty:
        minx, miny, maxx, maxy = boundary.total_bounds
        m.fit_bounds([[miny, minx], [maxy, maxx]], padding=(24, 24))
    return m

