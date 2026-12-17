"""Layered architecture. Named local parts, staged placement and project blueprints.
All coordinates in a placement are bottom-centre boundary coordinates, not pixels.
"""
from pathlib import Path
import json
from random import Random
from PIL import Image, ImageDraw, ImageOps, ImageColor


def _palette(s):
    return ['#'+c for c in s.split()]


INK='#20182d'
WOOD=_palette('3a2335 713b34 ae5935 d78b43 f6c772')
ICE=_palette('183341 255660 338186 65afa2 aae1ce f4f3df')
SAND=_palette('75364a a85246 d57849 eda660 fcd492 fff0c2')
TILE=_palette('16324e 195267 22837d 53c4a0 a5ebba')
STEEL=_palette('221f42 323762 456094 7996c3 c4dcf5 e8f7ff')
NEON=_palette('372868 6348a3 b24ea2 f87891 ffbc9b')
LAMP='#fff29a'
BLUE='#38f7f7'


class Brush:
    def __init__(self,w,h):
        self.im=Image.new('RGBA',(w,h)); self.d=ImageDraw.Draw(self.im)

    def box(self,x,y,X,Y,c,edge=None): self.d.rectangle((x,y,X,Y),c,outline=edge)
    def poly(self,pts,c,edge=None): self.d.polygon(pts,c,outline=edge)
    def oval(self,x,y,X,Y,c,edge=None): self.d.ellipse((x,y,X,Y),c,outline=edge)
    def line(self,pts,c,width=1): self.d.line(pts,c,width)


def _fjord(key,r,t):
    b=Brush(64,76); w=WOOD; c=ICE
    if key=='lodge':
        b.box(9,43,54,74,w[0],INK)
        for y in range(46,73,4):
            b.box(10,y,53,y+2,w[1]); b.line([10,y,46,y],w[2]); x=r.randrange(12,40)
            b.line([x,y+1,x+6,y+1],w[2])
        for x in [10,23,38,51]:
            b.box(x,43,x+2,73,w[2],w[0]); b.line([x,48,x,69],w[3]); b.box(x,68,x+2,72,c[1])
        for x in [14,41]:
            b.box(x,51,x+8,64,INK); b.box(x+1,52,x+7,62,'#ed8035'); b.box(x+2,52,x+6,59,LAMP)
            b.line([x+4,52,x+4,62],w[0]); b.line([x,57,x+8,57],w[1]); b.line([x-1,64,x+9,64],w[4])
        b.poly([25,73,25,55,31,49,38,55,38,73],w[3],INK)
        b.poly([27,73,27,56,31,52,36,56,36,73],w[1],INK)
        for x in [28,31,34]:b.line([x,57,x,71],w[2])
        b.line([28,61,35,61],INK);b.line([28,68,35,68],INK);b.box(33,64,34,65,LAMP)
        b.box(24,72,39,75,c[1],INK);b.line([25,72,38,72],c[4]);b.line([24,74,39,74],c[3])
    elif key=='crest':
        b.poly([1,45,12,36,31,7,33,7,52,36,62,45,61,49,2,49],c[0],INK)
        for y in range(14,46,4):
            half=int((y-7)*.70); b.line([32-half,y,32+half,y],c[2]);
            for x in range(33-half,31+half,4):
                b.line([x,y+1,x+2,y+1],r.choice(c[1:4]))
        b.poly([10,46,31,17,53,46],w[1],INK)
        for x in range(14,51,4):
            top=20+int(abs(x-31)*1.25);b.line([x,top,x,45],w[0]);b.line([x+1,top,x+1,43],w[2])
        b.line([8,46,31,15,55,46],w[0],4);b.line([9,45,31,15,54,45],w[3],2)
        b.line([12,45,31,22,50,45],w[4]);b.line([14,46,23,35,31,46,40,35,49,46],w[3],2)
        b.poly([25,34,31,27,38,34,31,42],w[4],INK);b.poly([28,34,31,30,35,34,31,38],c[1]);b.box(30,33,32,35,LAMP)
        b.box(5,45,58,49,w[1],INK);b.line([6,46,57,46],w[4]);b.line([11,48,53,48],w[2]);
        for x in [6,13,20,43,50,57]:b.box(x,48,x+1,50,w[0]);b.box(x,48,x,48,w[4])
        for flip in (False,True):
            def side(pts): return [63-v if flip and i%2==0 else v for i,v in enumerate(pts)]
            b.line(side([2,43,10,38,29,10]),c[4],2);b.line(side([3,43,9,41]),c[5]);
            b.poly(side([32,12,22,7,22,2,25,1,29,4,25,4,26,6,33,9]),w[3],INK)
            b.line(side([23,3,25,2,27,3]),w[4]); b.line(side([1,42,4,47,7,46]),w[3],2)
        b.box(30,6,33,11,w[4],w[0])
    elif key=='wing':
        b.box(15,47,48,74,w[1],INK)
        for y in range(52,72,4):b.line([16,y,47,y],w[2]); b.line([16,y+2,47,y+2],w[0])
        for x in [17,32,44]:b.box(x,50,x+2,72,w[3],w[0])
        b.box(22,54,29,64,INK);b.box(23,55,28,62,'#f89b45');b.box(24,55,27,59,LAMP);b.line([25,54,25,62],w[1]);b.line([22,58,29,58],w[1]);
        b.line([20,65,31,65],w[4]);b.box(16,70,47,73,c[1]);b.line([16,70,47,70],c[3]);
        b.poly([9,50,27,27,50,27,53,51,10,51],c[0],INK)
        for y in range(29,49,4):
            x0=27-(y-28)*3//4
            b.line([x0,y,49,y],c[2]);
            for x in range(x0,48,5):b.line([x,y+1,x+3,y+1],r.choice(c[1:4]))
        b.line([11,48,28,28,47,28],c[5],2);b.line([10,50,49,50],w[3]);b.line([13,47,18,47],c[4]);
    else:
        b.box(19,29,44,73,w[1],INK)
        for x in range(21,44,4):b.line([x,32,x,72],w[3]);b.line([x+1,32,x+1,72],w[0]);
        b.box(18,29,45,45,w[2],INK);b.line([18,43,44,43],w[4]);
        for x in [21,29,37]:b.box(x,32,x+5,41,'#ff913e',INK);b.line([x+2,33,x+2,38],LAMP,2)
        b.poly([13,31,31,2,33,2,50,31],c[1],INK)
        for j in range(10,31,4):
            dx=(j-3)*3//5;b.line([32-dx,j,32+dx,j],c[2]);b.line([32-dx,j,31,j],c[3]);
        b.line([14,29,31,3],c[5],2);b.line([14,31,49,31],w[3]);b.box(30,0,33,4,w[4],INK)
    return b.im


def _oasis(key,r,t):
    b=Brush(64,76); s=SAND; a=TILE
    def rim(x,y,X):
        b.box(x,y,X,y+5,a[1],INK);b.line([x+1,y+1,X-1,y+1],s[5]);
        for i in range(x+2,X-1,4):b.line([i,y+3,i+1,y+2,i+2,y+3],a[4]);
    def arch(x,y,w,h):
        b.poly([x,y+h,x,y+6,x+w//2,y,x+w,y+6,x+w,y+h],s[5],s[1]);
        b.poly([x+2,y+h,x+2,y+7,x+w//2,y+3,x+w-2,y+7,x+w-2,y+h],a[0],s[0]);
        b.line([x+3,y+7,x+w//2,y+4,x+w-3,y+7],a[3]);
    if key in ('hostel','annex','spire'):
        x,y,X={'hostel':(7,39,56),'annex':(14,46,49),'spire':(22,20,41)}[key]
        b.box(x,y,X,74,s[3],INK);b.box(x+1,y,X-7,72,s[4]);b.box(X-6,y,X-1,73,s[2]);
        for i in range(12):
            xx=r.randrange(x+1,X-10); yy=r.randrange(y+7,72);b.line([xx,yy,xx+2,yy],s[3]);
        b.line([x+1,70,X-1,70],s[1]);b.line([x+1,71,X-1,71],s[5]);rim(x-2,y,X+2)
        if key=='hostel':
            arch(21,46,20,27); b.box(26,57,36,72,s[0]);b.line([31,56,31,72],INK); b.box(32,63,33,64,LAMP)
            for xx in [10,43]:
                b.box(xx,51,xx+6,65,s[5],s[2]);b.box(xx+1,52,xx+5,63,a[1]);
                for yy in range(54,64,4):b.line([xx+1,yy,xx+3,yy-2,xx+5,yy,xx+3,yy+2,xx+1,yy],a[3]);
            b.box(19,72,43,75,s[1],INK);b.line([20,72,42,72],s[5]);b.line([19,74,43,74],s[3]);
            b.poly([14,46,47,46,52,53,9,53],'#b3343e',s[0]);
            for i in range(7):
                xx=10+i*6; col=['#cd3848','#ffcb6b'][i%2];
                b.poly([xx,52,14+5*i,47,18+5*i,47,xx+5,52,xx+5,54,xx+2,56,xx,54],col,s[0]);
        elif key=='annex':
            for xx in [16,27]:
                arch(xx,52,10,16);b.box(xx+4,60,xx+6,65,'#f59e49');b.line([xx+5,59,xx+5,62],LAMP)
            for xx in [15,24,33,42]: b.box(xx,42,xx+4,46,s[3],s[1]);b.line([xx,42,xx+4,42],s[5]);
        else:
            rim(19,38,44);arch(25,24,11,13);b.box(29,31,32,36,LAMP);b.box(23,15,40,20,s[4],INK)
            b.poly([21,16,24,10,31,4,38,10,42,16],a[2],INK);b.line([24,14,31,6],a[4],2);b.line([31,0,31,6],s[2]);b.box(30,1,32,3,s[5]);
            for yy in [49,59]:b.box(29,yy,32,yy+6,s[0]);
    elif key=='terrace':
        b.box(8,39,55,71,s[3],INK); b.box(9,42,49,66,s[4]);rim(6,39,57)
        for x in [12,26,40]:
            arch(x,46,11,13);b.box(x+4,53,x+7,58,'#f18c3c'); b.line([x+5,52,x+5,56],s[5])
        rim(6,59,57); b.line([9,66,53,66],s[2])
    elif key=='dome':
        b.oval(11,16,52,50,a[2],INK);b.poly([13,29,17,21,25,16,31,10,38,16,46,21,50,29],a[2]);
        for x0,dx,c in [(15,6,a[4]),(23,3,a[3]),(31,0,a[3]),(39,-3,a[1]),(47,-6,a[1])]:
            b.line([31,12,x0+dx,20,x0,29,x0,38],c,2)
        b.line([12,32,50,32],a[1]);b.line([12,34,50,34],a[4]);b.box(10,36,53,41,s[3],INK)
        b.line([31,4,31,13],s[1]); b.oval(29,9,33,13,s[4],s[1]);b.d.arc((28,0,36,8),15,245,s[3],2)
        b.d.rectangle((0,42,63,75),0)
    else:
        for x,y,dx in [(15,30,8),(8,40,12),(34,47,-3)]:
            b.line([x+dx,72,x+dx//2,y+15,x,y],s[0],4); b.line([x+dx-1,72,x+dx//2-1,y+15,x-1,y],s[3]);
            for d,h in [(-13,6),(-10,-4),(-4,-9),(6,-7),(14,3),(9,8)]:
                b.poly([x,y,x+d//2,y+h-4,x+d,y+h,x+d//2,y+h-1],a[2],a[1]);b.line([x,y,x+d//2,y+h-3],a[3]);
    return b.im


def _orbital(key,r,t):
    b=Brush(64,76); s=STEEL;p=NEON
    if key in ('pod','lab'):
        y=38 if key=='pod' else 43
        for x in [11,45]:
            b.poly([x,57,x+7,57,x+7,72,x+11,74,x-4,74,x,69],s[2],INK); b.line([x+1,62,x+1,69],s[4]);
        b.poly([1,y+6,8,y,55,y,62,y+6,62,59,55,66,8,66,1,59],s[3],INK)
        b.poly([2,57,61,57,61,59,54,65,9,65,2,59],s[1]);b.line([5,60,57,60],s[2]);
        b.line([3,y+6,9,y+1,54,y+1],s[5],2)
        b.box(6,y+5,57,57,s[1],INK);b.box(7,y+6,56,55,s[0]);
        for x in [8,17,26,35,44]:
            b.box(x,y+7,x+7,54,s[2]);b.line([x,y+8,x+7,y+8],BLUE);b.line([x+1,53,x+5,53],s[3]);
        for x in [2,58]:b.box(x,49,x+3,54,p[3],s[0]);b.line([x+1,50,x+1,52],p[4]);
        if key=='pod':
            b.poly([20,67,20,47,25,42,38,42,43,47,43,67],s[4],INK);
            b.box(23,48,40,67,s[1],INK);b.line([31,49,31,66],INK);b.line([25,50,38,50],p[3],2);
            for x in [25,36]:b.line([x,54,x,61],BLUE);b.line([x+1,54,x+1,58],s[3]);
            b.poly([24,66,39,66,46,75,17,75],s[1],INK)
            for yy in [68,71,74]:b.line([23-(yy-68)//2,yy,40+(yy-68)//2,yy],s[4]);
        else:
            b.box(12,39,49,43,s[2],INK);b.line([14,40,48,40],p[3]);
            for xx in range(13,50,6):b.line([xx,39,xx,42],INK)
    elif key=='antenna':
        b.box(29,24,34,74,s[2],INK);b.line([31,22,31,63],s[4]);b.line([31,22,39,12],s[2],2);
        b.poly([15,9,49,25,44,29,34,30,24,27,17,20],s[3],INK);b.line([16,10,48,25],s[5],2)
        b.line([31,17,38,8],s[2],2);b.oval(36,6,40,10,p[3],INK)
        b.line([30,41,20,48,20,61],s[1],3);b.box(25,36,38,41,s[4],INK);b.line([27,38,36,38],p[2]);
    elif key=='halo':
        b.oval(3,13,60,40,s[1],INK);b.oval(9,17,54,34,0,INK);b.d.arc((4,14,59,38),175,354,s[4],2)
        b.d.arc((5,14,58,38),9,170,BLUE,2);b.line([31,24,31,55],s[1],5);b.line([30,24,30,55],s[4]);
        b.poly([23,26,31,5,40,26,31,36],p[1],INK);b.poly([25,25,31,8,31,33],p[3]);b.line([26,25,31,10],p[4]);
    else:
        b.box(28,38,35,68,s[1],INK);b.poly([7,26,61,34,55,55,1,47],s[2],INK)
        for i in range(6):
            for j in range(2):
                x=9+8*i-3*j;y=28+i+10*j
                b.poly([x,y,x+6,y+1,x+4,y+9,x-2,y+8],p[(i+j)%2],s[3]);
        b.line([8,27,59,34],s[4]);
    # Chasing service lights: one pulse per cycle, fixed silhouette.
    if key in ('lab','pod'):
        for i in range(3):b.box(9+3*i,62,10+3*i,62,BLUE if i==int(3*t) else s[2])
    return b.im


def _placements(*placements):
    return [dict(use=k,at=[x,y],flip=flip) for k,x,y,flip in placements]


def _layout(style,level):
    parts=[]
    def put(k,x,y,flip=False):parts.append((style+'.'+k,x,y,flip))
    if style=='fjord':
        if level==3:
            put('watch',64,80);put('watch',34,101);put('watch',94,101)
        if level>=2:
            put('wing',28,122);put('wing',100,122,True)
        put('lodge',64,125);put('crest',64,125)
    elif style=='oasis':
        if level==3:
            put('spire',35,91); put('spire',93,91,True);put('dome',64,82);put('terrace',64,82)
        if level>=2:
            put('palms',34,112);put('annex',29,122);put('annex',99,122,True)
        put('dome',64,125);put('hostel',64,125)
    elif style=='orbital':
        if level==3:put('halo',64,77);put('lab',64,79)
        if level>=2:
            put('array',33,94);put('array',95,94,True);put('lab',64,102)
        if level<3:put('antenna',78 if level==1 else 52,122 if level==1 else 101)
        if level==3:put('lab',34,118);put('lab',94,118,True)
        put('pod',64,125)
    return _placements(*parts)


SETS={'fjord':(_fjord,('lodge','crest','wing','watch')),
      'oasis':(_oasis,('hostel','dome','annex','spire','palms','terrace')),
      'orbital':(_orbital,('pod','lab','antenna','halo','array'))}


def _dims(pair):
    w,h=pair
    if not all(type(x)==int and 1<=x<=2048 for x in (w,h)):raise ValueError('architecture dimensions must be 1..2048')
    return w,h


def _asset(key,spec,base,colors,seed,t):
    if spec is None:
        family,_,piece=key.partition('.')
        if family not in SETS or piece not in SETS[family][1]: raise ValueError('unknown building part: '+key)
        return SETS[family][0](piece,Random(f'{seed}:{key}'),t)
    if 'file' in spec:
        with Image.open(base/spec['file']) as src:
            if src.format!='PNG':raise ValueError('expected PNG module')
            _dims(src.size); return src.convert('RGBA')
    colors={**colors,**spec.get('colors',{})}
    def color(k):return ImageColor.getcolor(colors.get(k,k),'RGBA')
    if 'rows' in spec:
        rows=spec['rows']; w,h=_dims((len(rows[0]),len(rows)))
        im=Image.new('RGBA',(w,h))
        for y,row in enumerate(rows):
            if len(row)!=w:raise ValueError('uneven architecture grid')
            for x,k in enumerate(row):
                if k!='.':im.putpixel((x,y),color(k))
        return im
    im=Image.new('RGBA',_dims(spec['size']));d=ImageDraw.Draw(im)
    for kind,pts,k,*args in spec['ops']:
        c=color(k)
        if kind=='line':d.line(pts,c,args[0] if args else 1)
        elif kind=='rect':d.rectangle(pts,c,outline=color(args[0]) if args else None)
        elif kind=='poly':d.polygon(pts,c,outline=color(args[0]) if args else None)
        elif kind=='oval':d.ellipse(pts,c,outline=color(args[0]) if args else None)
        elif kind=='cut':d.rectangle(pts,0)
        else:raise ValueError('unknown architecture brush: '+kind)
    return im


def render(layer,size,seed,t,base):
    """Render a building, not the scene; Studio owns whole-layer transforms."""
    base=Path(base); data={}
    if 'blueprint' in layer:
        path=base/layer['blueprint']; data=json.loads(path.read_text(encoding='utf-8-sig'));base=path.parent
    style=layer.get('style',data.get('style','custom' if data or 'parts' in layer else 'fjord'))
    level=layer.get('level',data.get('level',1))
    if style not in (*SETS,'custom'):raise ValueError('unknown architecture style: '+style)
    if type(level)!=int or not 1<=level<=(99 if style=='custom' else 3):raise ValueError('invalid architecture level')
    output=_dims(layer.get('size',size)); native=_dims(layer.get('native',data.get('native',[128,128] if style!='custom' else output)))
    parts=_layout(style,level)+data.get('parts',[])+layer.get('parts',[])
    library={**data.get('library',{}),**layer.get('library',{})}
    colors={**data.get('colors',{}),**layer.get('colors',{})}
    hidden=set(data.get('omit',[])+layer.get('omit',[])); cache={}; out=Image.new('RGBA',native); budget=0
    if not parts:raise ValueError('empty architecture blueprint')
    for part in parts:
        key=part['use']
        if key in hidden or not part.get('from',1)<=level<=part.get('to',99):continue
        if key not in cache:cache[key]=_asset(key,library.get(key),base,colors,seed,t%1)
        asset=cache[key]
        if part.get('flip'):asset=ImageOps.mirror(asset)
        x,y=part['at']; ax,ay=part.get('pivot',[asset.width//2,asset.height]); n,dx,dy=part.get('repeat',[1,0,0]);
        if type(n)!=int or not 1<=n<=256:raise ValueError('invalid architecture repeat count')
        budget+=n*asset.width*asset.height
        if budget>67108864:raise ValueError('architecture placement budget exceeded')
        for i in range(n):out.alpha_composite(asset,(x-ax+i*dx,y-ay+i*dy))
    if output==native:return out
    ratio=min(output[0]/native[0],output[1]/native[1]);target=tuple(max(1,round(v*ratio)) for v in native)
    dst=Image.new('RGBA',output);dst.paste(out.resize(target,Image.Resampling.NEAREST),((output[0]-target[0])//2,output[1]-target[1]));return dst
