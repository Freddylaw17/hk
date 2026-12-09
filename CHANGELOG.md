# Changelog


## 9 December 2026 (key facts 數據重點)

- New bilingual page `/hk/facts/`: ten questions and answers computed from
  `data.json` by `scripts/build_area_pages.py`, with FAQPage structured data.
  District pages now carry `dateModified`.
- IndexNow: after each GitHub Pages build, the site's URLs are sent to Bing.
## 9 December 2026 (later)

Data, from the Government's Address Lookup Service (fetched in GitHub Actions,
applied offline; see README "Address Lookup Service check"):
- 40 points moved to an ALS point with the same street and number (or building);
  TPU, DCCA and nearest MTR recomputed. The largest moves: 觀塘駿業街58號 1.8 km,
  北角英皇道52-56號 1.7 km, 北角英皇道275號 1.5 km.
- 20 district labels set to the official district; the directory's label kept
  in the new field `dd` (`district_listed` in the exports). District
  mismatches: 22 → 2.
- `meta.coverage` churches per district recounted (11 districts changed).
- Shared-point groups with different addresses: 18 → 11.

Checks:
- `scripts/apply_als.py --check` runs in CI.
- Review lists: `data/review/hk_point_moves.csv`, `hk_district_relabels.csv`,
  `hk_unverified_points.csv` (128 points no ALS candidate supports).

## 9 December 2026

Data:
- 000449 (中華基督教禮賢會梨木樹堂): flag `district_mismatch` → `fixed_district`.
  Its point, district (荃灣區) and DCCA agree.
- `meta.ird` recounted: 240 churches not found on the s88 list, not 242
  (the figure predated the removal of two churches).

Checks:
- `validate.py`: the geocode flag must agree with the polygon test both ways;
  `meta.ird` and the per-district totals in `meta.coverage` must equal the
  counts.
- New `scripts/review_shared_points.py` and `data/review/hk_shared_points.csv`:
  the 135 groups of churches at one point, classed same_building (116),
  different_address (18, to check) and missing_address (1). Run in CI.

Page:
- On phones, a 20 px strip is left clear below the tab row.
- The "Freddy Law" link now goes to linktr.ee/storiusfreddy.
