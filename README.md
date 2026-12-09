# Hong Kong 1500 Churches and Community Data 香港 1500 間教會與社區數據

An interactive map of 1,555 church congregations in Hong Kong (1,501 Protestant,
51 Catholic, 3 Orthodox), set against census, poverty, housing, school,
social-service and transport data for the 18 districts.

互動地圖，收錄全港 1,555 個堂會（基督新教 1,501、天主教 51、東正教 3），並配合
十八區的人口普查、貧窮、房屋、學校、社福及交通數據。

**Live map 網上地圖:** https://freddylaw17.github.io/hk-churches-and-data/

## What is here 內容

| Path | Contents |
|---|---|
| `index.html`, `sg9hk.js` | The map page (no build step) 地圖網頁 |
| `data.json` | Churches, schools, social-service units, seminaries, camps, other religions, district statistics and method notes 主要數據 |
| `d18.json`, `dcca.json`, `tpu.json` | District, constituency and TPU boundaries and statistics 分區界線及統計 |
| `mtr.json`, `ext.json`, `denom.json`, `grow.json`, `est.json` | Railway, planned housing, denominations, growth and estimates |
| `church_*_audit.csv` | Audit trails for attendance, founding years and names/denominations 查核紀錄 |
| `exports/` | Generated CSV and GeoJSON for reuse 可供重用的 CSV 及 GeoJSON |
| `bm/`, `t3d/` | Saved base-map and 3D tiles 已保存的底圖及立體圖塊 |
| `scripts/` | Build and validation scripts 建置及檢查程式 |

### Fields in `exports/churches.csv`

`id` (HKCRM directory number), `name_zh`, `name_en`, `tradition` (P Protestant,
C Catholic, O Orthodox), `family`, `denomination`, `district`, `address`,
`phone`, `website`, `website_status` (active / live / down / parked / none / na,
checked Nov 2026), `languages`, `language_basis` (d default, n from name,
m published by parish), `venue_type`, `lat`, `lon`, `geocode_quality`
(ok, fixed_district, district_mismatch, none, or the source of a manual pin),
`tpu`, `dcca`, `ird_s88_status` (n own name, p parent body, x not found),
`sources`, `source_url`, `verified_date`, `nearest_mtr_*`, `founded_year`,
`founded_source`, `attendance`, `attendance_source`.

100 congregations have no coordinates (`geocode_quality = none`) and are not in
`churches.geojson`.

## Checks 檢查

```sh
python3 scripts/build.py --check   # exports/ matches data.json
python3 scripts/validate.py        # ids, required fields, every point inside HK and its district
python3 scripts/check_assets.py    # every file the page loads exists
```

`validate.py` tests each church point against the district polygons in
`d18.json`. 22 points fall in a neighbouring district; all 22 are already
marked `district_mismatch` in the data and listed in `data/known_issues.json`.
The check fails on any new mismatch.

## Run locally 本機執行

```sh
python3 -m http.server
# open http://localhost:8000/
```

## Licences 授權

- Code: [MIT](LICENSE)
- Data: [ODbL 1.0](data/LICENSE.md), because part of it comes from OpenStreetMap
- Base-map images in `bm/`: © Lands Department HKSAR, not covered by these
  licences
- Sources and required credits: [NOTICE.md](NOTICE.md)

Corrections are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
歡迎指正，請參閱 CONTRIBUTING.md。
