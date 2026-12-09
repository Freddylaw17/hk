#!/usr/bin/env python3
"""Build static, crawlable district pages: district/<slug>/index.html and district/index.html.

Every figure comes from data.json (the same numbers the map shows):
- churches[...]: a church belongs to the district in its address (d), as on the map's district view.
- districts[...]: 2025 population (ser["2025"] x 1,000), residents over 15 minutes' walk from any
  church (out15), 2031 projection (p31), 2021 census measures.
Churches per 10,000 people = churches listed in the district / 2025 population x 10,000, the same
formula the map's district layer uses (index.html, unit 'd18'), so page and map agree.

Run:  python3 scripts/build_area_pages.py          (writes the pages)
      python3 scripts/build_area_pages.py --check  (fails if the pages are out of date)
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://churchmaps.org/hk/"
FORM = ("https://docs.google.com/forms/d/e/1FAIpQLSdaLDKCJtkuvz92Xxd69RItHqAGXkJtExk556lm7zQhsX7q_A/"
        "viewform?usp=pp_url&entry.548406283=Hong+Kong+%E9%A6%99%E6%B8%AF")
CF = ("<script defer src='https://static.cloudflareinsights.com/beacon.min.js' "
      "data-cf-beacon='{\"token\": \"8e891e6416bf46d38b02eb0858897c32\"}'></script>")
TRAD = {"P": "Protestant 基督教", "C": "Catholic 天主教", "O": "Orthodox 東正教"}
e = html.escape


def fam_labels():
    t = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    i = t.index("FAM={")
    j = t.index("}", t.index("FAM={") + 5)
    while not re.search(r"\]\s*$", t[i:j]):  # the closing brace of FAM follows a ]
        j = t.index("}", j + 1)
    return {k: (z, en) for k, z, en in re.findall(r"(\w+):\[\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]([^'\"]+)['\"]\s*\]", t[i:j])}


def slug(en):
    return re.sub(r"[^a-z0-9]+", "-", en.lower()).strip("-")


def mtr(m):
    return f"{m[0]} {m[1]} · {m[2]} m" if isinstance(m, list) and len(m) == 3 else ""


def num(x, d=0):
    return f"{x:,.{d}f}"


CSS = """*{box-sizing:border-box}body{margin:0;font:16px/1.6 Inter,-apple-system,"Segoe UI","Noto Sans TC","PingFang HK",sans-serif;color:#17192a;background:#f7f7fb}
main{max-width:860px;margin:0 auto;padding:20px 16px 48px}a{color:#3b2a8f}nav.crumbs{font-size:14px;color:#5d6278}
h1{font-size:28px;line-height:1.25;margin:8px 0 4px}h2{font-size:20px;margin:28px 0 8px}.lead{font-size:18px}
.kpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:16px 0}.kpi div{background:#fff;border:1px solid #d9dce6;border-radius:12px;padding:10px 12px}
.kpi b{display:block;font-size:24px}.kpi span{font-size:13px;color:#5d6278}.btn{display:inline-block;background:#3b2a8f;color:#fff;text-decoration:none;border-radius:999px;padding:10px 18px;font-weight:600;margin:6px 8px 6px 0}
table{width:100%;border-collapse:collapse;background:#fff;font-size:14px}th,td{text-align:left;padding:6px 8px;border-bottom:1px solid #e5e8f0;vertical-align:top}th{background:#eef0f4}
.note{font-size:14px;color:#5d6278}footer{margin-top:32px;font-size:14px;color:#5d6278}.tw{overflow-x:auto}"""


def page(title, desc, url, body, ld):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Church Maps 教會地圖">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="https://churchmaps.org/hk.jpg">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{CSS}</style></head><body><main>
{body}
<footer>Data: <a href="{BASE}">Hong Kong church map 香港教會地圖</a> (ODbL) · <a href="{BASE}exports/churches.csv">download churches CSV 下載</a> ·
<a href="{FORM}" target="_blank" rel="noopener">Report a correction 回報更正</a> · Made by <a href="https://linktr.ee/freddylaw">Freddy Law</a></footer>
</main>{CF}</body></html>
"""


def build():
    J = json.load(open(os.path.join(ROOT, "data.json"), encoding="utf-8"))
    D, CH = J["districts"], J["churches"]
    FAM = fam_labels()
    asof = J["meta"].get("built", "")
    for zh, v in D.items():  # same formula as the map's district layer
        v["lst"] = sorted([c for c in CH if c.get("d") == zh], key=lambda c: (c.get("e") or c.get("n") or ""))
        v["cnt"] = len(v["lst"])
        v["pop25"] = round(v["ser"]["2025"] * 1000)
        v["per10k"] = round(v["cnt"] / v["pop25"] * 1e4, 2)
        v["ppc"] = round(v["pop25"] / v["cnt"])
    order = sorted(D, key=lambda k: D[k]["per10k"])  # fewest churches per 10,000 first
    rank = {k: i + 1 for i, k in enumerate(order)}
    out = {}
    rows = []
    for zh, v in D.items():
        en, s = v["en"], slug(v["en"])
        url = f"{BASE}district/{s}/"
        lst, cnt = v["lst"], v["cnt"]
        nP = sum(c.get("t") == "P" for c in lst); nC = sum(c.get("t") == "C" for c in lst)
        r = rank[zh]
        rk_zh = "在全港 18 區中最低。" if r == 1 else f"在全港 18 區中排第 {r} 低。"
        rk_en = "the lowest" if r == 1 else f"the {r}{'nd' if r == 2 else 'rd' if r == 3 else 'th'} lowest"
        fact_zh = (f"{zh}有 {cnt} 間教會，2025 年人口約 {num(v['pop25'])}，即每萬人 {v['per10k']:.2f} 間，{rk_zh}"
                   f"約 {v['out15']:.1f}% 居民步行 15 分鐘內沒有教會。")
        fact_en = (f"{en} has {cnt} churches and about {num(v['pop25'])} residents (2025 estimate): "
                   f"{v['per10k']:.2f} churches per 10,000 people, {rk_en} of Hong Kong's 18 districts. "
                   f"About {v['out15']:.1f}% of residents live more than 15 minutes' walk from any church.")
        title = f"Churches in {en}, Hong Kong · {zh}教會 | Church Maps"
        desc = f"{fact_zh} {fact_en}"[:300]
        trs = "".join(
            f"<tr><td>{e(c.get('n') or '')}<br>{e(c.get('e') or '')}</td><td>{e(c.get('den') or ' '.join(FAM.get(c.get('f'), ('', ''))) or TRAD.get(c.get('t'), ''))}</td>"
            f"<td>{e(c.get('a') or '')}</td><td>{e(mtr(c.get('mt')))}</td></tr>"
            for c in lst)
        body = f"""<nav class="crumbs"><a href="https://churchmaps.org/">Church Maps</a> › <a href="{BASE}">Hong Kong 香港</a> › <a href="{BASE}district/">Districts 十八區</a> › {e(zh)}</nav>
<h1>{e(zh)}教會 · Churches in {e(en)}</h1>
<p class="lead">{e(fact_zh)}</p><p>{e(fact_en)}</p>
<div class="kpi"><div><b>{cnt}</b><span>churches 教會（基督教 {nP} · 天主教 {nC}{f' · 其他 {cnt-nP-nC}' if cnt-nP-nC else ''}）</span></div>
<div><b>{v['per10k']:.2f}</b><span>per 10,000 people 每萬人 · rank {r} of 18 (1 = fewest 最少)</span></div>
<div><b>{num(v['pop25'])}</b><span>residents, 2025 estimate 2025 年人口</span></div>
<div><b>{num(v['ppc'])}</b><span>people per church 每間教會人口</span></div>
<div><b>{v['out15']:.1f}%</b><span>over 15 min walk from a church 步行 15 分鐘內沒有教會</span></div>
<div><b>{num(v['p31'])}</b><span>projected population 2031 推算人口</span></div></div>
<h2>Community 社區（2021 人口普查）</h2>
<div class="kpi"><div><b>{v['age65']:.1f}%</b><span>aged 65+ 65 歲或以上</span></div><div><b>{v['degree']:.1f}%</b><span>degree holders 學位程度</span></div>
<div><b>HK${num(v['hh_income'])}</b><span>median household income 住戶入息中位數</span></div><div><b>{v['public_rent']:.1f}%</b><span>in public rental housing 公屋</span></div>
<div><b>{v['nonchinese']:.1f}%</b><span>non-Chinese 非華裔</span></div></div>
<p><a class="btn" href="{BASE}">Open the map 打開地圖</a><a class="btn" href="{BASE}district/" style="background:#fff;color:#3b2a8f;border:1px solid #3b2a8f">All 18 districts 十八區比較</a></p>
<h2>Churches in {e(zh)} 本區教會名單（{cnt}）</h2>
<p class="note">Each church is counted in the district of its address, as on the map. 教會按地址所屬分區計算，與地圖相同。</p>
<div class="tw"><table><tr><th>Church 教會</th><th>Denomination 宗派</th><th>Address 地址</th><th>MTR 港鐵</th></tr>{trs}</table></div>
<p class="note">Figures as of {e(asof)}. Sources and method: <a href="https://github.com/Freddylaw17/hk">github.com/Freddylaw17/hk</a>.</p>"""
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "WebPage", "url": url, "name": title, "description": desc, "inLanguage": ["en", "zh-Hant-HK"],
             "isPartOf": {"@type": "WebSite", "name": "Church Maps 教會地圖", "url": "https://churchmaps.org/"},
             "about": {"@type": "AdministrativeArea", "name": f"{en} District, Hong Kong", "alternateName": zh},
             "author": {"@type": "Person", "name": "Freddy Law", "url": "https://linktr.ee/freddylaw"}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Church Maps", "item": "https://churchmaps.org/"},
                {"@type": "ListItem", "position": 2, "name": "Hong Kong", "item": BASE},
                {"@type": "ListItem", "position": 3, "name": "Districts", "item": f"{BASE}district/"},
                {"@type": "ListItem", "position": 4, "name": en, "item": url}]}]}
        out[f"district/{s}/index.html"] = page(title, desc, url, body, ld)
        rows.append((r, zh, en, s, v))
    rows.sort()
    lo, hi = rows[0], rows[-1]
    trs = "".join(f"<tr><td>{r}</td><td><a href=\"{s}/\">{e(zh)} {e(en)}</a></td><td>{v['cnt']}</td><td>{num(v['pop25'])}</td>"
                  f"<td>{v['per10k']:.2f}</td><td>{v['out15']:.1f}%</td></tr>" for r, zh, en, s, v in rows)
    fz = (f"香港十八區之中，每萬人教會數最少的是{lo[1]}（{lo[4]['per10k']:.2f} 間），"
          f"最多的是{hi[1]}（{hi[4]['per10k']:.2f} 間）。")
    fe = (f"Of Hong Kong's 18 districts, {lo[2]} has the fewest churches per 10,000 people ({lo[4]['per10k']:.2f}) "
          f"and {hi[2]} the most ({hi[4]['per10k']:.2f}).")
    url = f"{BASE}district/"
    title = "Churches in Hong Kong's 18 districts · 香港十八區教會數目 | Church Maps"
    body = f"""<nav class="crumbs"><a href="https://churchmaps.org/">Church Maps</a> › <a href="{BASE}">Hong Kong 香港</a> › Districts 十八區</nav>
<h1>香港十八區教會 · Churches in Hong Kong's 18 districts</h1>
<p class="lead">{e(fz)}</p><p>{e(fe)}</p>
<p class="note">Ranked by churches per 10,000 people, fewest first: churches in the district ÷ 2025 population × 10,000, as on the map. 按每萬人教會數排列，由少至多：區內教會數 ÷ 2025 年人口 × 10,000，與地圖相同。</p>
<div class="tw"><table><tr><th>Rank</th><th>District 地區</th><th>Churches 教會</th><th>Population 2025 人口</th><th>Per 10,000 每萬人</th><th>&gt;15 min walk 步行15分鐘外</th></tr>{trs}</table></div>
<p><a class="btn" href="{BASE}">Open the map 打開地圖</a></p>
<p class="note">Figures as of {e(asof)}. Sources and method: <a href="https://github.com/Freddylaw17/hk">github.com/Freddylaw17/hk</a>.</p>"""
    ld = {"@context": "https://schema.org", "@type": "WebPage", "url": url, "name": title, "description": f"{fz} {fe}",
          "inLanguage": ["en", "zh-Hant-HK"], "isPartOf": {"@type": "WebSite", "name": "Church Maps 教會地圖", "url": "https://churchmaps.org/"}}
    out["district/index.html"] = page(title, f"{fz} {fe}", url, body, ld)
    return out


def main():
    pages = build()
    check = "--check" in sys.argv
    bad = []
    for rel, txt in pages.items():
        p = os.path.join(ROOT, rel)
        if check:
            if not os.path.exists(p) or open(p, encoding="utf-8").read() != txt:
                bad.append(rel)
        else:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w", encoding="utf-8").write(txt)
    if check and bad:
        sys.exit("Out of date (run scripts/build_area_pages.py): " + ", ".join(bad))
    print(f"{len(pages)} district pages {'up to date' if check else 'written'}")


if __name__ == "__main__":
    main()
