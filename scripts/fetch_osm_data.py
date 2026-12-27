"""Refresh the project's offline GeoJSON layers from OpenStreetMap."""
from pathlib import Path
import argparse
import sys
import geopandas as gpd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from plugins.osm_data import fetch_osm_layers
DATA = ROOT / "data"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Fetch and report without writing GeoJSON files")
    args = parser.parse_args()
    layers = fetch_osm_layers(gpd.read_file(DATA / "boundary.geojson"))
    for name, frame in layers.items():
        path = DATA / f"{name}.geojson"
        if not args.dry_run:
            frame.to_file(path, driver="GeoJSON")
        print(f"{name}: {len(frame)} đối tượng")
        for _, row in frame.head(5).iterrows():
            p = row.geometry
            print(f"  {row.get('name', '(không tên)')} | https://www.openstreetmap.org/?mlat={p.y:.6f}&mlon={p.x:.6f}#map=18/{p.y:.6f}/{p.x:.6f}")

if __name__ == "__main__":
    main()
