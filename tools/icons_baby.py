"""Usage: python3 -I icons_baby.py <iconDir: has full-1024.png maskable-1024.png foreground-1024.png> <webDir> <androidResDir>"""
import sys, glob
from PIL import Image, ImageDraw
src, web, res = sys.argv[1:4]
full = Image.open(f"{src}/full-1024.png").convert("RGBA")
mask = Image.open(f"{src}/maskable-1024.png").convert("RGBA")
fg = Image.open(f"{src}/foreground-1024.png").convert("RGBA")
def sz(im, s): return im.resize((s, s), Image.LANCZOS)
def rounded(im, s, r=0.22, circle=False):
    o = sz(im, s); m = Image.new("L", (s*4, s*4), 0); d = ImageDraw.Draw(m)
    (d.ellipse if circle else lambda b, **k: d.rounded_rectangle(b, radius=int(s*4*r), **k))([0, 0, s*4-1, s*4-1], fill=255)
    o.putalpha(m.resize((s, s), Image.LANCZOS)); return o
for s in (192, 512):
    sz(full, s).save(f"{web}/icons/icon-{s}.png")
    sz(mask, s).save(f"{web}/icons/maskable-{s}.png")
sz(full, 180).convert("RGB").save(f"{web}/icons/apple-touch-icon.png")
rounded(full, 64).save(f"{web}/icons/favicon-64.png")
dens = {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}
for d, k in dens.items():
    s = int(48*k)
    rounded(full, s, 0.2).save(f"{res}/mipmap-{d}/ic_launcher.png")
    rounded(full, s, circle=True).save(f"{res}/mipmap-{d}/ic_launcher_round.png")
    sz(fg, int(108*k)).save(f"{res}/mipmap-{d}/ic_launcher_foreground.png")
for f in glob.glob(f"{res}/drawable*/splash.png"):
    w, h = Image.open(f).size
    im = Image.new("RGBA", (w, h), (0x34, 0x52, 0xE1, 255)); e = sz(fg, int(min(w, h)*0.55))
    im.alpha_composite(e, ((w-e.width)//2, (h-e.height)//2)); im.convert("RGB").save(f)
print("baby icons ok")
