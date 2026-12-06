"""Usage: python3 -I patch_icon.py <file.html> <full-1024.png>: baby-head brand mark + favicon, embedded as data URIs."""
import sys, io, base64
from PIL import Image, ImageDraw
p, src = sys.argv[1:3]
s = open(p, encoding='utf-8').read()
full = Image.open(src).convert('RGBA')
def uri(im):
    b = io.BytesIO(); im.save(b, 'PNG', optimize=True); return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
brand = full.resize((96, 96), Image.LANCZOS)
fav = full.resize((64, 64), Image.LANCZOS); m = Image.new('L', (256, 256), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 255, 255], radius=56, fill=255); fav.putalpha(m.resize((64, 64), Image.LANCZOS))
old_brand = '<div class="brand-icon" aria-hidden="true">🌱</div>'
assert s.count(old_brand) == 1, 'brand anchor'
s = s.replace(old_brand, f'<div class="brand-icon" aria-hidden="true" style="background:none;overflow:hidden"><img src="{uri(brand)}" alt="" width="34" height="34" style="display:block;width:100%;height:100%"/></div>')
i = s.index('<link rel="icon" href="data:image/svg+xml,'); j = s.index('/>', i) + 2
s = s[:i] + f'<link rel="icon" type="image/png" href="{uri(fav)}" />' + s[j:]
open(p, 'w', encoding='utf-8').write(s); print('icon patched')
