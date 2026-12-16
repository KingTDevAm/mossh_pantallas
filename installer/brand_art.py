"""Build original MOSSH x KingTdev setup artwork. Pillow is build-time only."""
from pathlib import Path
import base64
import io
import math
import os
import re
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "installer" / "artwork"
OUT.mkdir(exist_ok=True)
INK = (15, 15, 18)
PAPER = (244, 242, 240)
RED = (247, 67, 52)
MUTED = (170, 170, 180)
VERSION = "03.6.2"

def font(size, bold=False):
    path=Path(os.environ.get("WINDIR", "C:/Windows"))/"Fonts"/("segoeuib.ttf" if bold else "segoeui.ttf")
    if not path.exists():
        path=Path("/usr/share/fonts/truetype/dejavu")/("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
    return ImageFont.truetype(str(path),size)

def mark(n=512):
    im=Image.new("RGB",(n,n),INK)
    d=ImageDraw.Draw(im)
    def p(x,y):return (round(n*x),round(n*y))
    d.rounded_rectangle((n*.10,n*.10,n*.90,n*.90),radius=round(n*.17),fill=RED)
    d.polygon([p(.23,.69),p(.23,.30),p(.31,.30),p(.49,.49),p(.67,.30),p(.75,.30),p(.75,.69),p(.65,.69),p(.65,.46),p(.49,.63),p(.33,.46),p(.33,.69)],fill=INK)
    d.ellipse((n*.78,n*.62,n*.86,n*.70),fill=INK)
    return im

def official_logo():
    source=(ROOT/"index.html").read_text(encoding="utf-8")
    match=re.search(r'<img src="data:image/[^;]+;base64,([^"]+)" alt="MOSSH BAR"',source)
    if not match:return None
    im=Image.open(io.BytesIO(base64.b64decode(match[1]))).convert("RGBA")
    if im.getbbox():im=im.crop(im.getbbox())
    return im

def panel():
    W,H=492,942
    im=Image.new("RGB",(W,H),INK)
    px=im.load()
    for y in range(H):
        for x in range(W):
            glow=math.exp(-(((x-430)/270)**2+((y-480)/370)**2))*0.66
            px[x,y]=(int(15+57*glow),int(15+7*glow),int(18+16*glow))
    d=ImageDraw.Draw(im)
    # Editorial grid; no animation or web assets in installer.
    d.rectangle((0,0,6,H),fill=RED)
    for x in range(30,W,49):d.line((x,280,x,735),fill=(34,30,36),width=1)
    for y in range(280,735,49):d.line((30,y,W-30,y),fill=(34,30,36),width=1)
    d.text((37,36),"KINGTDEV / SOFTWARE",font=font(19,True),fill=MUTED)
    d.line((37,78,W-37,78),fill=(69,58,61),width=2)
    logo=official_logo()
    if logo:
        logo.thumbnail((410,128),Image.Resampling.LANCZOS)
        im.paste(logo,(37+(410-logo.width)//2,104+(128-logo.height)//2),logo)
    else:d.text((37,115),"MOSSH",font=font(89,True),fill=PAPER)
    d.text((39,247),"VISUAL STUDIO",font=font(25,True),fill=PAPER)
    # Custom waveform artwork, inspired by signal paths, not a screenshot.
    for i in range(26):
        pts=[]
        for x in range(31,W-30,3):
            t=(x-31)/(W-61)
            envelope=math.sin(math.pi*t)**1.4
            y=505+(i-13)*10+math.sin(t*math.pi*3.2+i*.16)*92*envelope+math.sin(t*math.pi*6-i*.08)*30*envelope
            pts.append((x,int(y)))
        c=(int(112+135*i/25),int(32+34*i/25),int(49+12*i/25))
        d.line(pts,fill=c,width=2 if i%4==0 else 1)
    d.rectangle((37,735,W-37,737),fill=RED)
    d.text((37,758),"CONTROL DE ESCENA",font=font(20,True),fill=PAPER)
    d.text((37,795),"Visuales  /  LED  /  Audio",font=font(19),fill=MUTED)
    d.text((37,826),"Remoto  /  Wi-Fi privado",font=font(19),fill=MUTED)
    d.text((37,887),"DESARROLLADO POR KingTdev",font=font(18,True),fill=PAPER)
    d.text((W-37,36),VERSION,font=font(18,True),fill=RED,anchor="ra")
    return im

def main():
    hero=panel()
    hero.save(OUT/"wizard-panel.bmp")
    symbol=mark()
    symbol.resize((164,164),Image.Resampling.LANCZOS).save(OUT/"wizard-mark.bmp")
    symbol.save(ROOT/"mossh.ico",sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
    # Small brand header for the desktop launcher; tkinter loads PNG natively.
    header=Image.new("RGB",(420,86),INK);g=ImageDraw.Draw(header)
    header.paste(symbol.resize((64,64),Image.Resampling.LANCZOS),(8,10))
    g.text((84,8),"MOSSH",font=font(32,True),fill=PAPER)
    g.text((86,49),"VISUAL STUDIO  /  KingTdev",font=font(15,True),fill=MUTED)
    header.save(ROOT/"launcher-brand.png")
    assert hero.size==(492,942) and symbol.size==(512,512)
    print("KingTdev setup artwork generated: panel, mark, ICO, launcher header")
if __name__=="__main__":main()
