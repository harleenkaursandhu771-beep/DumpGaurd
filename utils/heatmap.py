"""
Heatmap Generator — Creates GeoJSON data and Folium heatmaps from dump locations.
"""

import json


def dumps_to_geojson(dumps: list) -> dict:
    """
    Convert a list of dump records to GeoJSON format.

    Args:
        dumps: List of dump dicts with lat, lng, severity, etc.

    Returns:
        GeoJSON FeatureCollection dict
    """
    severity_colors = {
        "minor": "#ffc107",
        "moderate": "#ff6b35",
        "severe": "#e94560"
    }

    features = []
    for dump in dumps:
        lat = dump.get("lat", 0)
        lng = dump.get("lng", 0)

        if lat == 0 and lng == 0:
            continue

        severity = dump.get("severity", "minor")

        feature = {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [lng, lat]  # GeoJSON uses [lng, lat]
            },
            "properties": {
                "dump_id": dump.get("dump_id", ""),
                "severity": severity,
                "confidence": dump.get("confidence", 0),
                "status": dump.get("status", "pending"),
                "source": dump.get("source", "unknown"),
                "detected_at": dump.get("detected_at", ""),
                "color": severity_colors.get(severity, "#ffc107"),
                "radius": {"minor": 8, "moderate": 12, "severe": 18}.get(severity, 8)
            }
        }
        features.append(feature)

    geojson = {
        "type": "FeatureCollection",
        "features": features
    }

    print(f"🗺️ GeoJSON generated with {len(features)} dump points")
    return geojson


def generate_folium_heatmap(dumps: list) -> str:
    """
    Generate an HTML heatmap using Folium.

    Args:
        dumps: List of dump dicts with lat, lng, severity

    Returns:
        HTML string of the heatmap
    """
    try:
        import folium
        from folium.plugins import HeatMap

        # Center on Bengaluru
        m = folium.Map(location=[12.9716, 77.5946], zoom_start=12, tiles="CartoDB dark_matter")

        severity_weight = {"minor": 0.3, "moderate": 0.6, "severe": 1.0}

        heat_data = []
        for dump in dumps:
            lat = dump.get("lat", 0)
            lng = dump.get("lng", 0)
            severity = dump.get("severity", "minor")
            weight = severity_weight.get(severity, 0.3)

            if lat != 0 and lng != 0:
                heat_data.append([lat, lng, weight])

        if heat_data:
            HeatMap(
                heat_data,
                radius=25,
                blur=15,
                gradient={0.2: '#ffc107', 0.5: '#ff6b35', 0.8: '#e94560', 1: '#c81d25'}
            ).add_to(m)

        return m._repr_html_()

    except ImportError:
        return "<p>Folium not installed. Run: pip install folium</p>"
