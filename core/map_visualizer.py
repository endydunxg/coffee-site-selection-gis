import folium
from html import escape

MAP_LAYERS = {
    "boundary": {"label": "Ranh giới nghiên cứu", "color": "#263238", "kind": "border"},
    "demand_area": {"label": "Vùng cầu", "color": "#42a5f5", "kind": "area"},
    "potential_area": {"label": "Vùng tiềm năng", "color": "#66bb6a", "kind": "area"},
    "roads": {"label": "Trục đường chính", "color": "#795548", "kind": "line"},
    "schools": {"label": "Trường học / KTX", "color": "#1565c0", "kind": "point"},
    "competitors": {"label": "Quán cạnh tranh", "color": "#c62828", "kind": "point"},
    "amenities": {"label": "Tiện ích", "color": "#6a1b9a", "kind": "point"},
    "candidate_points": {"label": "Lưới ứng viên (ẩn ban đầu)", "color": "#00897b", "kind": "point"},
    "top5": {"label": "Top 5 điểm tối ưu", "color": "#ff8f00", "kind": "point"},
}


def build_legend_html(dark=False):
    """Build a compact legend using the exact style configuration used by the map."""
    bg = "#1f2937" if dark else "#ffffff"
    fg = "#f9fafb" if dark else "#1f2937"
    border = "#475569" if dark else "#d1d5db"
    items = []
    for style in MAP_LAYERS.values():
        color = style["color"]
        shape = {
            "point": f"width:12px;height:12px;border-radius:50%;background:{color};border:1px solid {color};",
            "area": f"width:16px;height:12px;background:{color}38;border:2px solid {color};",
            "line": f"width:18px;height:0;border-top:4px solid {color};",
            "border": f"width:16px;height:12px;background:transparent;border:2px solid {color};",
        }[style["kind"]]
        items.append(
            f'<div style="display:flex;align-items:center;gap:8px;min-width:190px;">'
            f'<span aria-hidden="true" style="display:inline-block;flex:none;{shape}"></span>'
            f'<span>{escape(style["label"])}</span></div>'
        )
    return (
        f'<div style="background:{bg};color:{fg};border:1px solid {border};border-radius:10px;'
        f'padding:10px 14px;margin-top:10px;display:flex;flex-wrap:wrap;gap:9px 18px;'
        f'font-size:13px;line-height:1.4;">'
        f'<strong style="width:100%;font-size:14px;">Chú thích bản đồ</strong>'
        f'{"".join(items)}</div>'
    )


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
        folium.GeoJson(boundary.__geo_interface__, name=MAP_LAYERS["boundary"]["label"], style_function=lambda _: {
            "color": MAP_LAYERS["boundary"]["color"], "weight": 2, "fillColor": "#eceff1", "fillOpacity": 0.12,
        }).add_to(m)
    for key in ("demand_area", "potential_area"):
        title, color = MAP_LAYERS[key]["label"], MAP_LAYERS[key]["color"]
        layer = context.get(key)
        if layer is not None and not layer.empty:
            folium.GeoJson(layer.__geo_interface__, name=title, style_function=lambda _, c=color: {
                "color": c, "fillColor": c, "weight": 1, "fillOpacity": 0.22,
            }).add_to(m)
    roads = context.get("roads")
    if roads is not None and not roads.empty:
        folium.GeoJson(roads.__geo_interface__, name=MAP_LAYERS["roads"]["label"], style_function=lambda _: {
            "color": MAP_LAYERS["roads"]["color"], "weight": 3,
        }).add_to(m)
    for key in ("schools", "competitors", "amenities"):
        _add_points(m, context.get(key), MAP_LAYERS[key]["label"], MAP_LAYERS[key]["color"], ("name", "type"), radius=5)
    _add_points(m, context.get("candidate_points"), MAP_LAYERS["candidate_points"]["label"], MAP_LAYERS["candidate_points"]["color"],
                ("candidate_id", "score", "school_count", "amenity_count"), radius=3, show=False)
    _add_points(m, context.get("top5"), MAP_LAYERS["top5"]["label"], MAP_LAYERS["top5"]["color"],
                ("name", "score", "school_count", "amenity_count"), radius=7)
    folium.LayerControl(collapsed=False).add_to(m)
    if boundary is not None and not boundary.empty:
        minx, miny, maxx, maxy = boundary.total_bounds
        m.fit_bounds([[miny, minx], [maxy, maxx]], padding=(24, 24))
    return m

