"""Regenerate 3 × 3 lodge contact sheet from the same JSON as Studio."""
import sys,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'forge'))
from pf_arch import render

if __name__=='__main__':
    base=Path(__file__).parent
    poster=Image.new('RGBA',(448,438),'#171929'); d=ImageDraw.Draw(poster)
    f=ImageFont.load_default(size=10)
    for i,r in enumerate(json.loads((base/'lodges.json').read_text())):
        layer=r['layers'][0]; x=8+i%3*146;y=7+i//3*144
        d.rounded_rectangle((x,y,x+139,y+136),5,'#272c44')
        im=render(layer,r['size'],r['seed'],0,base)
        d.text((x+5,y+3),r['name'].replace('_','\n').upper(),'#ffd79b',font=f,spacing=2)
        left,_,right,_=im.getbbox()
        d.ellipse((x+left+2,y+121,x+right+10,y+130),'#151826');poster.alpha_composite(im,(x+6,y+2))
    dest=ROOT/'examples/arch/compare.png'; dest.parent.mkdir(exist_ok=True,parents=True)
    poster.resize((1344,1314),Image.Resampling.NEAREST).save(dest)
