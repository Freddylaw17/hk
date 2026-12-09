#!/usr/bin/env python3
"""Check data.json for structural and geographic errors.

Geographic test: each church point must lie inside Hong Kong and inside
the polygon of the district it names (d18.json, the 18 District Council
districts). Known mismatches are listed in data/known_issues.json; the
check fails on any new mismatch, and on any listed one that is now fixed
(so the list is kept honest). Use --update-known to rewrite the list.
Standard library only.
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOWN = ROOT / "data" / "known_issues.json"
HK_BBOX = (22.13, 22.58, 113.82, 114.45)  # lat min/max, lon min/max
# Flagged district_mismatch by the source pipeline, but the point lies inside
# the named district in d18.json (boundary case; source address district differs).
FLAG_ONLY = {"000449"}
REQUIRED = ("i", "t", "f", "s")  # plus a Chinese or English name


def inside_ring(x, y, ring):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][:2]
        xj, yj = ring[j][:2]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def polygons(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    return geom["coordinates"]


def inside(x, y, geom):
    for poly in polygons(geom):
        if inside_ring(x, y, poly[0]) and not any(inside_ring(x, y, h) for h in poly[1:]):
            return True
    return False


def main():
    d = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    dist = json.loads((ROOT / "d18.json").read_text(encoding="utf-8"))["features"]
    names = {f["properties"]["zh"] for f in dist}
    errors, issues = [], {}

    if len(dist) != 18:
        errors.append(f"d18.json has {len(dist)} districts, expected 18")
    ch = d["churches"]
    ids = [c.get("i") for c in ch]
    if len(set(ids)) != len(ids):
        errors.append("duplicate church ids")
    for c in ch:
        cid = c.get("i")
        miss = [k for k in REQUIRED if c.get(k) in (None, "", [])]
        if not (c.get("n") or c.get("e")):
            miss.append("n|e")
        if miss:
            errors.append(f"{cid}: missing {miss}")
        if c.get("d") is not None and c["d"] not in names:
            errors.append(f"{cid}: unknown district {c['d']!r}")
        la, lo = c.get("la"), c.get("lo")
        if (la is None) != (lo is None):
            errors.append(f"{cid}: only one of lat/lon")
            continue
        if la is None:
            if c.get("g") != "none":
                errors.append(f"{cid}: no coordinates but geocode_quality={c.get('g')!r}")
            continue
        if not (HK_BBOX[0] <= la <= HK_BBOX[1] and HK_BBOX[2] <= lo <= HK_BBOX[3]):
            errors.append(f"{cid}: point {la},{lo} outside Hong Kong")
            continue
        found = [f["properties"]["zh"] for f in dist if inside(lo, la, f["geometry"])]
        if c.get("d") and c["d"] not in found:
            issues[cid] = {"name": c["n"], "district": c["d"],
                           "point_in": found[0] if found else "sea/outside polygons",
                           "flag": c.get("g")}

    for key in ("seminaries", "schools", "units", "other", "camps", "excluded"):
        for it in d[key]:
            la, lo = it.get("la"), it.get("lo")
            if la is not None and not (HK_BBOX[0] <= la <= HK_BBOX[1] and HK_BBOX[2] <= lo <= HK_BBOX[3]):
                errors.append(f"{key}: {it.get('n')!r} at {la},{lo} outside Hong Kong")

    # The page's own geocode flag should agree with the polygon test.
    for c in ch:
        if c.get("g") == "district_mismatch" and c["i"] not in issues and c["i"] not in FLAG_ONLY:
            errors.append(f"{c['i']}: flagged district_mismatch in data.json but point lies in its district")

    if "--update-known" in sys.argv:
        KNOWN.parent.mkdir(exist_ok=True)
        KNOWN.write_text(json.dumps({"district_mismatch": issues}, ensure_ascii=False, indent=1) + "\n",
                         encoding="utf-8")
        print(f"wrote {len(issues)} known district mismatches")
    known = json.loads(KNOWN.read_text(encoding="utf-8"))["district_mismatch"] if KNOWN.exists() else {}
    new = sorted(set(issues) - set(known))
    fixed = sorted(set(known) - set(issues))
    for cid in new:
        errors.append(f"{cid}: new district mismatch {issues[cid]}")
    for cid in fixed:
        errors.append(f"{cid}: listed in known_issues.json but no longer mismatched; remove it")

    print(f"{len(ch)} churches, {sum(c.get('la') is not None for c in ch)} with coordinates, "
          f"{len(issues)} known district mismatches")
    if errors:
        print("\n".join(errors))
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
