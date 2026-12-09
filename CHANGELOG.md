# Changelog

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
