#!/usr/bin/env python3
"""Copy everything the site shows from the NB Classic app repository, so the site says exactly
what the app and the App Store listing say.

Usage: python3 tools/sync.py [path/to/NBCameraClassic]   (default: ../NBCameraClassic)

- tools/listing/<locale>.json   the App Store listing (name, subtitle, promo, description)
- tools/films.json              the 13 film stocks: names, box art, packs (from FilmStock.swift)
- tools/app-strings/<lang>.json the app's own translations of the film blurbs, pack names and
                                Classic Club features, so the site uses the app's wording
- assets/prints/<id>.webp       one print per film, rendered by the app's film engine (Film Lab)
- assets/tex/*.webp             the app's leatherette, brushed-metal, paper and grain textures
- assets/icon.png, favicon.png  the app icon
- assets/shots/<lang>/*.webp    the App Store screenshots' raw captures, when present
"""
import json, pathlib, re, shutil, subprocess, sys, tempfile

from PIL import Image, ImageEnhance

SITE = pathlib.Path(__file__).resolve().parents[1]
APP = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else SITE.parent / "NBCameraClassic").resolve()
LANGS = {"en": "en-US", "zh-Hans": "zh-Hans", "zh-Hant": "zh-Hant", "ja": "ja", "ko": "ko", "de": "de-DE",
         "fr": "fr-FR", "es": "es-ES", "it": "it", "pt-BR": "pt-BR", "ru": "ru"}
APP_STRINGS = ["Essentials", "Cinema Pack", "Nostalgia Pack", "Studio Pack", "Instant Pack",
               "Film names and box art are original to NB Classic and do not represent real products.",
               "Join Classic Club", "Book", "Tabletop", "Cover mirror", "Darkroom", "Film Fridge"]


def swift(path):
    return (APP / "NBCameraClassic" / path).read_text()


def films():
    src = swift("Film/FilmStock.swift")
    kinds = dict(re.findall(r'case \.(\w+): "([A-Z &]+)"', src.split("enum FilmPack")[0]))
    packs = re.findall(r'case \.(\w+): "([^"]+ Pack|Essentials)"', src)
    pack_blurbs = dict(re.findall(r'case \.(\w+): "([^"]+\.)"', src.split("var blurb")[1].split("var stocks")[0]))
    stocks = []
    for block in src.split("FilmStock(\n")[1:]:
        field = lambda name: re.search(rf'{name}: (?:"([^"]+)"|([\w.]+))', block)
        art = re.search(r'base: RGB\(hex: 0x(\w+)\), accent: RGB\(hex: 0x(\w+)\), ink: RGB\(hex: 0x(\w+)\), pattern: \.(\w+)', block)
        stocks.append({
            "id": field("id").group(1), "name": field("name").group(1), "iso": int(field("iso").group(2)),
            "kind": kinds[field("kind").group(2).lstrip(".")], "pack": field("pack").group(2).lstrip("."),
            "base": "#" + art.group(1), "accent": "#" + art.group(2), "ink": "#" + art.group(3), "pattern": art.group(4),
            "blurb": re.search(r'blurb: "([^"]+)"', block).group(1),
            "border": re.search(r'defaultBorder: \.(\w+)', block).group(1),
        })
    features = re.findall(r'case \.\w+: "([^"]+)"', swift("Store/ProductCatalog.swift").split("var title")[1].split("var symbol")[0])
    return {"stocks": stocks, "packs": [{"id": i, "title": t, "blurb": pack_blurbs[i]} for i, t in packs],
            "clubFeatures": features}


def app_strings(data):
    keys = set(APP_STRINGS) | {s["blurb"] for s in data["stocks"]} | {p["title"] for p in data["packs"]} \
        | {p["blurb"] for p in data["packs"]} | set(data["clubFeatures"])
    out = SITE / "tools/app-strings"
    out.mkdir(exist_ok=True)
    for lang in LANGS:
        source = APP / f"scripts/l10n/{lang}.json"
        if lang != "en" and not source.exists():
            print(f"warning: the app has no {lang} translation yet; skipped")
            continue
        table = {k: k for k in keys} if lang == "en" else json.loads(source.read_text())
        missing = sorted(k for k in keys if k not in table)
        if missing:
            raise SystemExit(f"{lang}: the app has no translation for {missing[:3]}")
        (out / f"{lang}.json").write_text(json.dumps({k: table[k] for k in sorted(keys)}, ensure_ascii=False, indent=2) + "\n")


def webp(src, dest, width=None, quality=82):
    dest.parent.mkdir(parents=True, exist_ok=True)
    args = ["cwebp", "-quiet", "-q", str(quality), "-metadata", "none"]
    if width:
        args += ["-resize", str(width), "0"]
    subprocess.run(args + [str(src), "-o", str(dest)], check=True)


def prints(data):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["zsh", str(APP / "scripts/filmlab/run.sh"), tmp], check=True, capture_output=True)
        for stock in data["stocks"]:
            webp(pathlib.Path(tmp) / f"{stock['id']}.png", SITE / f"assets/prints/{stock['id']}.webp", width=480)


def textures():
    """The app blends these grey tiles over colour at reduced strength; bake the strength in."""
    strength = {"TexLeather": 0.55, "TexBrushed": 0.8, "TexPaper": 0.6, "TexFilmGrain": 0.5}
    for name, k in strength.items():
        img = Image.open(APP / f"NBCameraClassic/Resources/Assets.xcassets/{name}.imageset/{name}.png").convert("L")
        img = ImageEnhance.Contrast(img).enhance(k)
        if name == "TexPaper":  # used with multiply: keep it near white, like the app's 15–25 % opacity
            img = img.point(lambda v: round(255 - (255 - v) * 0.28))
        with tempfile.NamedTemporaryFile(suffix=".png") as f:
            img.save(f.name)
            webp(pathlib.Path(f.name), SITE / f"assets/tex/{name[3:].lower()}.webp", quality=70)


def icon():
    src = APP / "NBCameraClassic/Resources/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png"
    img = Image.open(src).convert("RGB")
    for size, name in ((512, "icon.png"), (180, "apple-touch-icon.png"), (64, "favicon.png")):
        img.resize((size, size), Image.LANCZOS).save(SITE / "assets" / name, optimize=True)


# The raw captures the site shows (see SHOTS in build.py).
SITE_SHOTS = ["IPHONE_69/01-camera", "IPHONE_69/04-darkroom", "IPHONE_DUO/01-cover", "IPHONE_DUO/02-book",
              "IPHONE_DUO/03-tabletop", "IPHONE_DUO/04-mirror"]
# Sheets on the slab-iPhone set are cover-screen captures; paint out the camera hole and status
# column beside it, exactly as scripts/screenshots/compose.py does for the App Store images.
HARDWARE_COLUMN = (1176, 66, 1342, 462)


def mask_hardware(img):
    x0, y0, x1, y1 = HARDWARE_COLUMN
    px = img.load()
    for y in range(y0, y1):
        left, right = px[x0 - 6, y], px[x1 + 4, y]
        for x in range(x0, x1):
            t = (x - x0) / (x1 - x0)
            px[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(left, right))
    return img


def shots():
    raw = APP / "store-listing/screenshots/raw"
    shutil.rmtree(SITE / "assets/shots", ignore_errors=True)
    count = 0
    for lang, locale in LANGS.items():
        for shot in SITE_SHOTS:
            png = raw / locale / f"{shot}.png"
            if not png.exists():
                continue
            img = Image.open(png).convert("RGB")
            if shot == "IPHONE_69/04-darkroom":
                img = mask_hardware(img)
            with tempfile.NamedTemporaryFile(suffix=".png") as f:
                img.save(f.name)
                webp(pathlib.Path(f.name), SITE / f"assets/shots/{lang}/{shot.replace('/', '-')}.webp", width=720, quality=80)
            count += 1
    return count


data = films()
(SITE / "tools/films.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
app_strings(data)
for lang, locale in LANGS.items():
    listing = APP / f"store-listing/locales/{locale}.json"
    if listing.exists():
        shutil.copy(listing, SITE / f"tools/listing/{locale}.json")
    else:
        print(f"warning: no {locale} store listing yet; skipped")
prints(data)
textures()
icon()
print(f"synced from {APP}: {len(data['stocks'])} films, {len(LANGS)} listings, {shots()} screenshots")
