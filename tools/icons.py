import sys, os
from PIL import Image, ImageFont, ImageDraw
out = sys.argv[1]; os.makedirs(out + "/icons", exist_ok=True)
font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
g = Image.new("RGBA", (160, 160), (0,0,0,0))
ImageDraw.Draw(g).text((0, 0), "\U0001F331", font=font, embedded_color=True)
g = g.crop(g.getbbox())
def icon(size, frac, round_=False):
    im = Image.new("RGBA", (size, size), (0x34,0x52,0xE1,255))
    gw = int(size*frac); e = g.resize((gw, int(gw*g.height/g.width)), Image.LANCZOS)
    im.alpha_composite(e, ((size-e.width)//2, (size-e.height)//2))
    if round_:
        m = Image.new("L", (size,size), 0); ImageDraw.Draw(m).rounded_rectangle([0,0,size-1,size-1], radius=int(size*0.22), fill=255)
        im.putalpha(m)
    return im
for s in (192, 512):
    icon(s, 0.58, True).save(f"{out}/icons/icon-{s}.png")
    icon(s, 0.46).save(f"{out}/icons/maskable-{s}.png")
icon(180, 0.58).convert("RGB").save(f"{out}/icons/apple-touch-icon.png")
icon(64, 0.62, True).save(f"{out}/icons/favicon-64.png")
print("ok", g.size)
