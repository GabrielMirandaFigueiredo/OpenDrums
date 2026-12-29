from PIL import Image, ImageDraw, ImageFont
import os
base = os.path.expanduser("~/workspace/opendrums/mixer/sprites")
strip = Image.open(os.path.join(base,"strip-completa.png")).convert("RGBA")
# recorta margens transparentes
bbox = strip.getbbox(); strip = strip.crop(bbox)
names = ["KICK","SNARE","TOM 1","TOM 2","FLOOR","HIHAT","CRASH","RIDE"]
buses = ["PARALELO","REVERB","MASTER"]
sw, sh = strip.size
scale = 880/sh
strip = strip.resize((int(sw*scale),880), Image.LANCZOS)
sw, sh = strip.size
wood, top = 46, 64
W = wood*2 + sw*(len(names)+len(buses)) + 8
H = top + sh + 20
img = Image.new("RGB",(W,H),(24,24,28))
d = ImageDraw.Draw(img)
# laterais madeira
for x0 in (0, W-wood):
    for i in range(wood):
        c = 92 + int(28*((i*7)%13)/13)
        d.line([(x0+i,0),(x0+i,H)], fill=(c, int(c*0.62), int(c*0.38)))
# barra superior
d.rectangle([wood,0,W-wood,top], fill=(16,17,20))
try:
    f_top = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",26)
    f_name = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",17)
except Exception:
    f_top = f_name = ImageFont.load_default()
d.text((wood+18,18),"Kit    Grooves    Mixer    Settings",font=f_top,fill=(235,225,205))
d.text((W-wood-330,18),"Sala Grande  ●━━○",font=f_top,fill=(240,180,90))
x = wood
for i,name in enumerate(names+buses):
    s = strip.copy()
    dd = ImageDraw.Draw(s)
    # cobre plaqueta e escreve nome
    dd.rectangle([6,sh-52,sw-6,sh-16], fill=(12,12,14))
    fn = f_name if len(name)<=6 else ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",13)
    tw = dd.textlength(name,font=fn)
    dd.text(((sw-tw)/2, sh-44), name, font=fn, fill=(240,240,235))
    if i >= len(names):  # buses levemente destacados
        dd.rectangle([0,0,sw-1,sh-1], outline=(240,180,90), width=2)
    img.paste(s,(x,top),s)
    x += sw
out = os.path.expanduser("~/workspace/opendrums/mixer/mixer-realista-v1.png")
img.save(out)
print(out, img.size)
