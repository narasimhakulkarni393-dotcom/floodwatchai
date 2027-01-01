"""Build geo/karnataka_districts.geojson from an OpenStreetMap Overpass export.

Usage: python scripts/build_district_map.py osm_geom.json
Get the input from https://overpass-api.de/api/interpreter with this query:
  [out:json][timeout:90];area["ISO3166-2"="IN-KA"][admin_level=4]->.a;
  rel(area.a)[boundary=administrative][admin_level=5];out geom;
Data (c) OpenStreetMap contributors, ODbL.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely.geometry import LineString, MultiPolygon, Point, mapping
from shapely.ops import linemerge, polygonize, unary_union

ROOT = Path(__file__).resolve().parents[1]
TOLERANCE_DEG = 0.004  # about 400 m; invisible at the size the map is drawn
# OSM relation id -> our slug (ids stay stable when districts are renamed)
SLUGS = {
    2019940: "chamarajanagar", 2020510: "mysuru", 2020511: "kodagu", 2020528: "dakshina-kannada",
    2020529: "udupi", 2020588: "bengaluru-rural", 2020589: "bengaluru-urban", 2020590: "kolar",
    2020591: "mandya", 2020603: "chikkamagaluru", 2020605: "hassan", 2020623: "chitradurga",
    2020624: "tumakuru", 2020648: "belagavi", 2020649: "shivamogga", 2020650: "uttara-kannada",
    2020666: "bagalkot", 2020667: "vijayapura", 2020668: "dharwad", 2020669: "gadag",
    2020670: "haveri", 2020692: "ballari", 2020693: "koppal", 2020694: "raichur",
    2020713: "kalaburagi", 2020723: "bidar", 3686856: "yadgir", 4210083: "davanagere",
    4452723: "chikkaballapura", 4458921: "ramanagara", 12255259: "vijayanagara",
}

# The dot marks the point we collect weather for. Only towns whose name differs from the district's.
TOWNS = {
    "bengaluru-rural": ("Doddaballapura", "ದೊಡ್ಡಬಳ್ಳಾಪುರ"),
    "dakshina-kannada": ("Mangaluru", "ಮಂಗಳೂರು"),
    "kodagu": ("Madikeri", "ಮಡಿಕೇರಿ"),
    "uttara-kannada": ("Karwar", "ಕಾರವಾರ"),
    "vijayanagara": ("Hosapete", "ಹೊಸಪೇಟೆ"),
    "bengaluru-urban": ("Bengaluru", "ಬೆಂಗಳೂರು"),
}


def build(src: Path) -> dict:
    relations = json.loads(src.read_text(encoding="utf-8"))["elements"]
    listing = (ROOT / "data/karnataka_districts.json").read_text(encoding="utf-8")
    districts = {d["slug"]: d for d in json.loads(listing)}

    members: dict[str, tuple[int, ...]] = {}
    ways: dict[int, LineString] = {}
    used_by: dict[int, set[str]] = {}
    for rel in relations:
        slug = SLUGS[rel["id"]]
        ids = []
        for m in rel["members"]:
            if m["type"] == "way" and m["role"] in ("outer", "inner", ""):
                ways[m["ref"]] = LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
                used_by.setdefault(m["ref"], set()).add(slug)
                ids.append(m["ref"])
        members[slug] = tuple(ids)

    # Simplify each border once per pair of neighbours, so both sides share identical points.
    groups: dict[frozenset[str], list[LineString]] = {}
    for way_id, slugs in used_by.items():
        groups.setdefault(frozenset(slugs), []).append(ways[way_id])
    borders = {}
    for key, lines in groups.items():
        merged = linemerge(lines) if len(lines) > 1 else lines[0]
        borders[key] = [g.simplify(TOLERANCE_DEG) for g in getattr(merged, "geoms", [merged])]

    features = []
    for slug, d in sorted(districts.items()):
        lines = [g for key, gs in borders.items() if slug in key for g in gs]
        shape = unary_union(list(polygonize(unary_union(lines))))
        parts = [p for p in getattr(shape, "geoms", [shape]) if p.area > 0.0005]  # drop specks
        shape = parts[0] if len(parts) == 1 else MultiPolygon(parts)
        assert shape.is_valid and not shape.is_empty, slug
        geometry = json.loads(
            json.dumps(mapping(shape)), parse_float=lambda x: round(float(x), 4)
        )
        props = {k: d[k] for k in ("slug", "name_en", "name_kn", "zone", "lat", "lon")}
        props["town_en"], props["town_kn"] = TOWNS.get(slug, (d["name_en"], d["name_kn"]))
        props["hq_inside"] = shape.covers(Point(d["lon"], d["lat"]))
        features.append({"type": "Feature", "properties": props, "geometry": geometry})
    return {
        "type": "FeatureCollection",
        "attribution": "© OpenStreetMap contributors (ODbL)",
        "features": features,
    }


if __name__ == "__main__":
    result = build(Path(sys.argv[1]))
    for f in result["features"]:
        if not f["properties"].pop("hq_inside"):
            print("HQ outside its boundary:", f["properties"]["slug"])
    out = ROOT / "geo/karnataka_districts.geojson"
    out.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(result['features'])} districts, {out.stat().st_size // 1024} KB")
