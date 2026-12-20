#!/usr/bin/env python3
"""Render the 1200×630 social preview (assets/og.jpg) with headless Chrome from the site's own
textures, icon and Film Lab prints. Usage: python3 tools/og.py"""
import pathlib, subprocess, tempfile

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
A = (ROOT / "assets").as_uri()
HTML = f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
body{{background:url({A}/tex/leather.webp) 0 0/300px, radial-gradient(ellipse at 30% 20%,#34302b,#1c1b1a 55%,#0f0e0d);
background-blend-mode:soft-light,normal;font-family:Futura;color:#f2ece1;position:relative}}
.plate{{position:absolute;left:0;right:0;top:0;height:22px;background:url({A}/tex/brushed.webp) 0 0/512px 96px,
linear-gradient(180deg,#fbfaf7,#e3e0da 30%,#b4b0a8 80%,#9d9890);background-blend-mode:overlay,normal;box-shadow:0 4px 12px rgba(0,0,0,.5)}}
.copy{{position:absolute;left:84px;top:118px;width:560px}}
.brand{{display:flex;align-items:center;gap:22px;margin-bottom:34px}}
.brand img{{width:104px;height:104px;border-radius:24px;box-shadow:0 14px 30px rgba(0,0,0,.6)}}
.brand span{{font-weight:700;font-size:34px;letter-spacing:.22em}}
h1{{margin:0 0 18px;font-weight:800;font-stretch:condensed;font-size:96px;line-height:.98;text-transform:uppercase;
text-shadow:0 -2px 0 rgba(0,0,0,.7)}}
p{{margin:0;font:600 30px/1.3 system-ui;color:#f6d08a}}
.prints{{position:absolute;right:70px;top:90px;width:460px;height:470px}}
.prints img{{position:absolute;width:250px;padding:12px 12px 14px;background:#f6f2e9;border-radius:3px;box-shadow:0 26px 50px rgba(0,0,0,.6)}}
.prints img:nth-child(1){{left:0;top:40px;transform:rotate(-8deg)}}
.prints img:nth-child(2){{left:190px;top:0;transform:rotate(5deg)}}
.prints img:nth-child(3){{left:96px;top:120px;transform:rotate(-1deg)}}
</style></head><body><div class="plate"></div>
<div class="copy"><div class="brand"><img src="{A}/icon.png"><span>NB CLASSIC</span></div>
<h1>Retro Film Camera</h1><p>13 original film stocks · Made first for iPhone Duo</p></div>
<div class="prints"><img src="{A}/prints/faded98.webp"><img src="{A}/prints/cine800t.webp"><img src="{A}/prints/sunny200.webp"></div>
</body></html>"""

with tempfile.TemporaryDirectory() as tmp:
    page, shot = pathlib.Path(tmp) / "og.html", pathlib.Path(tmp) / "og.png"
    page.write_text(HTML, encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--allow-file-access-from-files", "--window-size=1200,630", "--virtual-time-budget=4000",
                    f"--screenshot={shot}", page.as_uri()], check=True, capture_output=True)
    Image.open(shot).convert("RGB").save(ROOT / "assets/og.jpg", quality=86, optimize=True, progressive=True)
print("wrote assets/og.jpg")
