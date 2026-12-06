import sys, os, glob
from PIL import Image, ImageFont, ImageDraw
res = sys.argv[1]
BLUE = (0x34,0x52,0xE1,255)
font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
g = Image.new("RGBA", (160,160), (0,0,0,0)); ImageDraw.Draw(g).text((0,0), "\U0001F331", font=font, embedded_color=True); g = g.crop(g.getbbox())
def place(im, frac):
    w = int(im.width*frac); e = g.resize((w, int(w*g.height/g.width)), Image.LANCZOS)
    im.alpha_composite(e, ((im.width-e.width)//2, (im.height-e.height)//2)); return im
dens = {'mdpi':1,'hdpi':1.5,'xhdpi':2,'xxhdpi':3,'xxxhdpi':4}
for d,k in dens.items():
    s = int(48*k); fg = int(108*k)
    sq = place(Image.new("RGBA",(s,s),BLUE), 0.58)
    m = Image.new("L",(s,s),0); ImageDraw.Draw(m).rounded_rectangle([0,0,s-1,s-1], radius=int(s*0.2), fill=255); sq.putalpha(m)
    sq.save(f"{res}/mipmap-{d}/ic_launcher.png")
    rd = place(Image.new("RGBA",(s,s),BLUE), 0.55); m = Image.new("L",(s,s),0); ImageDraw.Draw(m).ellipse([0,0,s-1,s-1], fill=255); rd.putalpha(m)
    rd.save(f"{res}/mipmap-{d}/ic_launcher_round.png")
    place(Image.new("RGBA",(fg,fg),(0,0,0,0)), 0.40).save(f"{res}/mipmap-{d}/ic_launcher_foreground.png")
for f in glob.glob(f"{res}/drawable*/splash.png"):
    w,h = Image.open(f).size
    im = Image.new("RGBA",(w,h),BLUE); e_w = int(min(w,h)*0.28); e = g.resize((e_w, int(e_w*g.height/g.width)), Image.LANCZOS)
    im.alpha_composite(e, ((w-e.width)//2, (h-e.height)//2)); im.convert("RGB").save(f)
open(f"{res}/values/ic_launcher_background.xml","w").write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">#3452E1</color>\n</resources>\n')
print("android icons ok")
