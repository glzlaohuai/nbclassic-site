#!/usr/bin/env python3
"""Generate the static NB Classic site in every app language.

Usage: python3 tools/build.py   (run tools/sync.py first to refresh data from the app)

- The landing page is laid out from the App Store listing (tools/listing/<locale>.json), so the
  site and the store always say the same thing. Film boxes, packs and Club features come from the
  app's own code and translations (tools/films.json, tools/app-strings/<lang>.json).
- Site-only copy (navigation, privacy policy, support) lives in tools/i18n/<lang>.json.
English is served at /, other languages at /<slug>/. No cookies, analytics or third-party requests.
"""
import html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
HOST = "nbclassic.hiimobapps.cn"
BASE = f"https://{HOST}/"
EMAIL = "494763134@qq.com"
UPDATED = "2026-12-20"  # privacy policy date, also used in the sitemap
APP_STORE_URL = "https://apps.apple.com/app/id6849747300"
# i18n file → (URL folder, App Store locale). Same languages as the app.
LANGS = {"en": ("", "en-US"), "zh-Hans": ("zh", "zh-Hans"), "zh-Hant": ("zh-hant", "zh-Hant"), "ja": ("ja", "ja"),
         "ko": ("ko", "ko"), "de": ("de", "de-DE"), "fr": ("fr", "fr-FR"), "es": ("es", "es-ES"), "it": ("it", "it"),
         "pt-BR": ("pt-br", "pt-BR"), "ru": ("ru", "ru")}
PAGES = {"index": "", "privacy": "privacy.html", "support": "support.html"}
# Lines per block of the store description; see store-listing/check_locale.py in the app repo.
SHAPE = [1, 7, 5, 6, 2, 2, 2, 6, 1, 2]
SHOTS = {  # (file stem in assets/shots/<lang>/, width, height) of the raw app captures
    "camera": ("IPHONE_69-01-camera", 936, 2034), "darkroom": ("IPHONE_69-04-darkroom", 1398, 2034),
    "cover": ("IPHONE_DUO-01-cover", 1398, 2034), "book": ("IPHONE_DUO-02-book", 1398, 985),
    "tabletop": ("IPHONE_DUO-03-tabletop", 1398, 1988), "mirror": ("IPHONE_DUO-04-mirror", 1398, 2034),
}
e = html.escape
CURRENT, PAGE_CURRENT = ' aria-current="true"', ' aria-current="page"'


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def listing(locale):
    d = read(TOOLS / "listing" / f"{locale}.json")
    blocks = [b.split("\n") for b in d["description"].split("\n\n")]
    if [len(b) for b in blocks] != SHAPE:
        raise SystemExit(f"{locale}: description shape {[len(b) for b in blocks]} ≠ {SHAPE}")

    def section(lines):
        return {"title": lines[0], "text": [l for l in lines[1:] if not l.startswith("• ")],
                "bullets": [l[2:] for l in lines[1:] if l.startswith("• ")]}

    links = [re.fullmatch(r"(.*?)\s*[:：]\s*(https://\S+)", line) for line in blocks[9]]
    if not all(links):
        raise SystemExit(f"{locale}: the description must end with the Terms of Use and Privacy Policy links")
    brand, _, tagline = re.split(r"(\s*[:：]\s*|\s+-\s+)", d["name"], maxsplit=1)
    club = section(blocks[7])
    return {"name": d["name"], "brand": brand, "tagline": tagline, "subtitle": d["subtitle"], "promo": d["promotionalText"],
            "intro": blocks[0][0], "films": section(blocks[1]), "feel": section(blocks[2]), "look": section(blocks[3]),
            "darkroom": section(blocks[4]), "duo": section(blocks[5]), "private": section(blocks[6]),
            "club": {"title": club["title"], "lead": club["text"][0], "plans": club["bullets"], "terms": club["text"][1]},
            "disclaimer": blocks[8][0], "terms": (links[0].group(1), links[0].group(2))}


def load():
    films = read(TOOLS / "films.json")
    out = {}
    for code, (slug, locale) in LANGS.items():
        if not (TOOLS / "i18n" / f"{code}.json").exists():
            print(f"skipped {code}: no tools/i18n/{code}.json yet")
            continue
        t = read(TOOLS / "i18n" / f"{code}.json")
        t.update(code=code, slug=slug, store=listing(locale), app=read(TOOLS / "app-strings" / f"{code}.json"), catalog=films)
        t["prefix"] = "../" if slug else ""
        out[code] = t
    return out


def url(t, page):
    return BASE + (t["slug"] + "/" if t["slug"] else "") + PAGES[page]


def shot(t, key, alt, cls="shot", lazy=True):
    stem, w, h = SHOTS[key]
    lang = t["code"] if (ROOT / f"assets/shots/{t['code']}/{stem}.webp").exists() else "en"
    if not (ROOT / f"assets/shots/{lang}/{stem}.webp").exists():
        raise SystemExit(f"missing screenshot assets/shots/en/{stem}.webp — run tools/sync.py after capturing")
    loading = ' loading="lazy" decoding="async"' if lazy else ' fetchpriority="high"'
    return (f'<img class="{cls}" src="{t["prefix"]}assets/shots/{lang}/{stem}.webp" alt="{e(alt)}" width="{w}" height="{h}"'
            f'{loading}>')


def head(t, all_t, page, title, desc):
    p = t["prefix"]
    alternates = "".join(f'<link rel="alternate" hreflang="{o["meta"]["lang"]}" href="{url(o, page)}">\n' for o in all_t.values())
    graph = [{"@type": "WebSite", "@id": BASE + "#website", "name": "NB Classic", "url": BASE,
              "inLanguage": [o["meta"]["lang"] for o in all_t.values()]},
             {"@type": "WebPage", "@id": url(t, page) + "#webpage", "url": url(t, page), "name": title, "description": desc,
              "inLanguage": t["meta"]["lang"], "isPartOf": {"@id": BASE + "#website"}}]
    if page == "index":
        graph.append({"@type": "MobileApplication", "name": t["store"]["name"], "operatingSystem": "iOS 26.0",
                      "applicationCategory": "PhotographyApplication", "url": APP_STORE_URL,
                      "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                      "publisher": {"@type": "Organization", "name": "hiimobapps"}})
    return f'''<!doctype html>
<html lang="{t["meta"]["lang"]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url(t, page)}">
{alternates}<link rel="alternate" hreflang="x-default" href="{url(all_t["en"], page)}">
<link rel="icon" href="{p}assets/favicon.png" type="image/png">
<link rel="apple-touch-icon" href="{p}assets/apple-touch-icon.png">
<meta name="theme-color" content="#1c1b1a">
<meta name="color-scheme" content="dark light">
<meta name="apple-itunes-app" content="app-id=6849747300">
<meta property="og:type" content="website">
<meta property="og:site_name" content="NB Classic">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url(t, page)}">
<meta property="og:locale" content="{t["meta"]["locale"]}">
<meta property="og:image" content="{BASE}assets/og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="{p}assets/styles.css">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)}</script>
</head>
<body class="page-{page}">
<a class="skip" href="#main">{e(t["skip"])}</a>
{plate(t, all_t, page)}
'''


def plate(t, all_t, page):
    """The site header is the camera's top plate: brushed chrome, screws, engraved markings."""
    home = "./" if page == "index" else "./"
    langs = "".join(
        f'<li><a href="{t["prefix"]}{o["slug"] + "/" if o["slug"] else ""}{PAGES[page]}" hreflang="{o["meta"]["lang"]}" '
        f'lang="{o["meta"]["lang"]}"{CURRENT if o is t else ""}>{e(o["meta"]["label"])}</a></li>'
        for o in all_t.values())
    n = t["nav"]
    anchors = "" if page != "index" else (
        f'<a href="#films">{e(n["films"])}</a><a href="#camera">{e(n["camera"])}</a>'
        f'<a href="#duo">{e(n["duo"])}</a><a href="#club">{e(n["club"])}</a>')
    return f'''<header class="plate">
<div class="wrap plate-in">
<a class="logo" href="{home}" aria-label="NB Classic">
<span class="ee" aria-hidden="true"></span>
<span class="logo-type"><span class="logo-name">NB CLASSIC</span><span class="logo-sub">C-35 · 26–50 mm</span></span>
</a>
<nav class="nav" aria-label="NB Classic">
{anchors}<a href="support.html"{PAGE_CURRENT if page == "support" else ""}>{e(n["support"])}</a>
<details class="langs"><summary aria-label="{e(t["language_label"])}"><span class="globe" aria-hidden="true"></span>{e(t["meta"]["label"])}</summary><ul>{langs}</ul></details>
</nav>
</div>
<span class="screw s1" aria-hidden="true"></span><span class="screw s2" aria-hidden="true"></span>
</header>
'''


def foot(t):
    n = t["nav"]
    return f'''<footer class="foot">
<div class="wrap foot-in">
<p class="foot-mark" aria-hidden="true">NB CLASSIC · C-35 · MADE FOR IPHONE</p>
<p><a href="support.html">{e(n["support"])}</a> · <a href="privacy.html">{e(n["privacy"])}</a> · {e(t["foot"]["contact"])}: <a href="mailto:{EMAIL}">{EMAIL}</a></p>
<p class="fine">{e(t["foot"]["rights"])} {e(t["foot"]["apple"])}</p>
</div>
</footer>
</body>
</html>
'''


def cta(t, extra=""):
    return (f'<a class="shutter{extra}" href="{APP_STORE_URL}"><span class="shutter-ring" aria-hidden="true"></span>'
            f'<span class="shutter-label">{e(t["hero"]["cta"])}</span></a>')


def box(t, s):
    """A film box end flap, drawn like the app's FilmBoxArtView."""
    return (f'<div class="box" data-pattern="{s["pattern"]}" style="--base:{s["base"]};--accent:{s["accent"]};--ink:{s["ink"]}" aria-hidden="true">'
            f'<span class="box-kind">{e(s["kind"])}</span><span class="box-name">{e(s["name"].upper())}</span>'
            f'<span class="box-iso"><small>ISO</small> {s["iso"]}<small class="box-exp">24 EXP</small></span></div>')


def fridge(t):
    app, films = t["app"], t["catalog"]
    shelves = []
    for pack in films["packs"]:
        stocks = [s for s in films["stocks"] if s["pack"] == pack["id"]]
        badge = t["films"]["free"] if pack["id"] == "essentials" else t["films"]["trial"]
        cards = "".join(
            f'<li class="film"><figure>{box(t, s)}'
            f'<img class="print border-{s["border"]}" src="{t["prefix"]}assets/prints/{s["id"]}.webp" width="480" height="640" '
            f'alt="{e(t["films"]["print_alt"].format(name=s["name"]))}" loading="lazy" decoding="async">'
            f'<figcaption><span class="film-name">{e(s["name"])}</span><span class="film-blurb">{e(app[s["blurb"]])}</span></figcaption>'
            f'</figure></li>' for s in stocks)
        shelves.append(f'<section class="shelf shelf-{pack["id"]}"><header class="shelf-head"><h3>{e(app[pack["title"]])}</h3>'
                       f'<span class="tag{" tag-free" if pack["id"] == "essentials" else ""}">{e(badge)}</span>'
                       f'<p>{e(app[pack["blurb"]])}</p></header><ul class="films">{cards}</ul></section>')
    return "".join(shelves)


def strip(t):
    """A strip of negatives-turned-prints that drifts by: every stock, edge-printed like 35 mm film."""
    films = t["catalog"]["stocks"]
    frames = "".join(
        f'<li><img src="{t["prefix"]}assets/prints/{s["id"]}.webp" alt="" width="480" height="640" loading="lazy" decoding="async">'
        f'<span class="edge">NB {e(s["name"].upper())} ▸ {i + 1}A</span></li>' for i, s in enumerate(films))
    return (f'<div class="strip" role="img" aria-label="{e(t["strip_label"])}"><ul class="strip-run">{frames}{frames}</ul></div>')


def bullets(items):
    return "<ul class=\"ticks\">" + "".join(f"<li>{e(x)}</li>" for x in items) + "</ul>"


def index(t, all_t):
    s = t["store"]
    d = t["duo"]
    club_features = "".join(f"<li>{e(t['app'][f])}</li>" for f in t["catalog"]["clubFeatures"])
    body = f'''<main id="main">
<section class="hero leather">
<div class="wrap hero-in">
<div class="hero-copy">
<p class="eyebrow">{e(s["brand"])}</p>
<h1>{e(s["tagline"])}</h1>
<p class="subtitle">{e(s["subtitle"])}</p>
<p class="lead">{e(s["intro"])}</p>
{cta(t)}
<p class="note">{e(t["hero"]["note"])}</p>
</div>
<div class="hero-device">
<div class="phone">{shot(t, "camera", t["hero"]["shot_alt"], lazy=False)}</div>
</div>
</div>
</section>
{strip(t)}
<section id="films" class="paper section">
<div class="wrap">
<header class="section-head"><h2>{e(s["films"]["title"])}</h2><p>{e(s["films"]["text"][0])}</p></header>
{bullets(s["films"]["bullets"])}
<div class="fridge">{fridge(t)}</div>
<p class="fine center">{e(s["disclaimer"])}</p>
</div>
</section>
<section id="camera" class="leather section">
<div class="wrap split">
<div class="split-copy">
<h2 class="engraved">{e(s["feel"]["title"])}</h2>
{bullets(s["feel"]["bullets"])}
<h2 class="engraved">{e(s["look"]["title"])}</h2>
{bullets(s["look"]["bullets"])}
</div>
<figure class="loupe">
<img class="print-large" src="{t["prefix"]}assets/prints/cine800t.webp" alt="{e(t["camera"]["print_caption"])}" width="480" height="640" loading="lazy" decoding="async">
<figcaption>{e(t["camera"]["print_caption"])}</figcaption>
</figure>
</div>
</section>
<section class="darkroom section">
<div class="wrap split reverse">
<div class="split-copy">
<h2 class="engraved">{e(s["darkroom"]["title"])}</h2>
<p>{e(s["darkroom"]["text"][0])}</p>
</div>
<div class="phone small">{shot(t, "darkroom", t["darkroom"]["shot_alt"])}</div>
</div>
<ul class="line" aria-hidden="true">{"".join(f'<li><img src="{t["prefix"]}assets/prints/{i}.webp" alt="" width="480" height="640" loading="lazy" decoding="async"></li>' for i in ("sunny200", "faded98", "mono400", "matcha400", "azure64"))}</ul>
</section>
<section id="duo" class="leather section">
<div class="wrap">
<header class="section-head light"><h2 class="engraved">{e(s["duo"]["title"])}</h2><p>{e(s["duo"]["text"][0])}</p></header>
<div class="duo">
<figure><div class="phone duo-cover">{shot(t, "cover", d["cover_alt"])}</div><figcaption>{e(d["cover"])}</figcaption></figure>
<figure><div class="phone duo-cover">{shot(t, "tabletop", d["tabletop_alt"])}</div><figcaption>{e(d["tabletop"])}</figcaption></figure>
<figure><div class="phone duo-cover">{shot(t, "mirror", d["mirror_alt"])}</div><figcaption>{e(d["mirror"])}</figcaption></figure>
<figure class="wide"><div class="phone duo-book">{shot(t, "book", d["book_alt"])}</div><figcaption>{e(d["book"])}</figcaption></figure>
</div>
</div>
</section>
<section class="private paper section">
<div class="wrap narrow center">
<span class="seal" aria-hidden="true"></span>
<h2>{e(s["private"]["title"])}</h2>
<p>{e(s["private"]["text"][0])}</p>
<p><a href="privacy.html">{e(t["nav"]["privacy"])} ›</a></p>
</div>
</section>
<section id="club" class="club section">
<div class="wrap split">
<div class="card-wrap">
<div class="card" role="img" aria-label="{e(t["club"]["card_alt"])}">
<span class="card-name">CLASSIC CLUB</span><span class="card-society">PHOTOGRAPHIC SOCIETY · EST. 1972</span>
<span class="card-member"><small>MEMBER</small>No. 0000 2026</span><span class="card-seal">NB</span>
</div>
</div>
<div class="split-copy">
<h2>{e(s["club"]["title"])}</h2>
<p>{e(s["club"]["lead"])}</p>
<ul class="benefits">{club_features}</ul>
<h3>{e(t["club"]["plans_title"])}</h3>
{bullets(s["club"]["plans"])}
<p class="fine">{e(s["club"]["terms"])} <a href="{e(s["terms"][1])}">{e(s["terms"][0])}</a></p>
{cta(t, " small")}
</div>
</div>
</section>
</main>
'''
    title = f'{s["name"]} — {s["subtitle"]}'
    return head(t, all_t, "index", title, s["promo"]) + body + foot(t)


def privacy(t, all_t):
    pv = t["privacy"]
    sections = "".join(
        f'<section><h2>{e(x["title"])}</h2>' + "".join(f"<p>{e(p)}</p>" for p in x["text"]) + "</section>" for x in pv["sections"])
    github = '<p><a href="https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement">GitHub Privacy Statement</a></p>'
    body = f'''<main id="main" class="manual paper">
<article class="wrap narrow doc">
<p class="doc-mark" aria-hidden="true">NB CLASSIC · C-35</p>
<h1>{e(pv["title"])}</h1>
<p class="fine">{e(pv["updated"].format(date=UPDATED))}</p>
<p class="lead-dark">{e(pv["intro"])}</p>
{sections}{github}
<p>{e(pv["contact"])} <a href="mailto:{EMAIL}">{EMAIL}</a></p>
</article>
</main>
'''
    return head(t, all_t, "privacy", f'{pv["title"]} — {t["store"]["brand"]}', pv["description"]) + body + foot(t)


def support(t, all_t):
    sp = t["support"]
    faq = "".join(f'<details class="qa"><summary>{e(x["q"])}</summary><p>{e(x["a"])}</p></details>' for x in sp["faq"])
    contact = e(sp["contact"]).replace(e("{email}"), f'<a href="mailto:{EMAIL}">{EMAIL}</a>')
    body = f'''<main id="main" class="manual paper">
<article class="wrap narrow doc">
<p class="doc-mark" aria-hidden="true">NB CLASSIC · C-35</p>
<h1>{e(sp["title"])}</h1>
<p class="lead-dark">{e(sp["intro"])}</p>
<div class="faq">{faq}</div>
<section class="contact"><h2>{e(sp["contact_title"])}</h2><p>{contact}</p>{cta(t, " small dark")}</section>
</article>
</main>
'''
    return head(t, all_t, "support", f'{sp["title"]} — {t["store"]["brand"]}', sp["description"]) + body + foot(t)


def not_found(t, all_t):
    nf = t["notfound"]
    # Served for any missing path, so links must be absolute.
    page = head(t, all_t, "index", f'{nf["title"]} — NB Classic', nf["text"]).replace('href="assets/', 'href="/assets/')
    page = page.replace('href="./"', 'href="/"').replace('href="support.html"', 'href="/support.html"')
    page = re.sub(r'href="(zh|zh-hant|ja|ko|de|fr|es|it|pt-br|ru)/"', r'href="/\1/"', page)
    page = page.replace('<link rel="canonical" href="https://nbclassic.hiimobapps.cn/">', '<meta name="robots" content="noindex">')
    body = f'''<main id="main" class="leather notfound">
<div class="wrap narrow center">
<p class="led big" aria-hidden="true">'-- -- --</p>
<h1>{e(nf["title"])}</h1>
<p>{e(nf["text"])}</p>
<p><a class="shutter small" href="/"><span class="shutter-ring" aria-hidden="true"></span><span class="shutter-label">{e(nf["back"])}</span></a></p>
</div>
</main>
'''
    return page + body + foot(t).replace('href="support.html"', 'href="/support.html"').replace('href="privacy.html"', 'href="/privacy.html"')


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    all_t = load()
    for t in all_t.values():
        folder = ROOT / t["slug"] if t["slug"] else ROOT
        write(folder / "index.html", index(t, all_t))
        write(folder / "privacy.html", privacy(t, all_t))
        write(folder / "support.html", support(t, all_t))
    write(ROOT / "404.html", not_found(all_t["en"], all_t))
    urls = "".join(
        f"<url><loc>{url(t, page)}</loc><lastmod>{UPDATED}</lastmod>"
        + "".join(f'<xhtml:link rel="alternate" hreflang="{o["meta"]["lang"]}" href="{url(o, page)}"/>' for o in all_t.values())
        + "</url>\n" for page in PAGES for t in all_t.values())
    write(ROOT / "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          f'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n{urls}</urlset>\n')
    write(ROOT / "robots.txt", f"User-agent: *\nAllow: /\nDisallow: /tools/\n\nSitemap: {BASE}sitemap.xml\n")
    print(f"built {len(all_t)} languages × {len(PAGES)} pages + 404, sitemap, robots")


main()
