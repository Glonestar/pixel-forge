"""Configurable full-frame lighting and looping pixel effects for Studio.

All positions are native pixels, +Y down; t is a normalized cycle. No assets,
world keys or sprite names are hard-coded. See reference/env.md for schema.
"""
from math import sin, cos, tau, hypot
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageColor, ImageDraw


def _color(c):
    rgb = ImageColor.getrgb(c) if isinstance(c, str) else c
    if len(rgb) != 3 or not all(0 <= v <= 255 for v in rgb):
        raise ValueError('expected #RRGGBB or RGB triple')
    return np.asarray(rgb, dtype=np.float32)


def _range(v, lo, hi, name):
    if not lo <= v <= hi:
        raise ValueError(f'{name} must be in {lo}..{hi}')
    return v


def _png(base, name, size):
    with Image.open(Path(base) / name) as src:
        if src.format != 'PNG' or src.size != size:
            raise ValueError('environment map must be a PNG matching the canvas')
        return src.convert('RGBA')


def _normals(im):
    # Luminance as pseudo-height, alpha as the bevel of an isolated sprite.
    alpha = np.asarray(im.getchannel('A'), np.float32) / 255
    height = alpha * (.45 + np.asarray(im.convert('L'), np.float32) / 400)
    a = np.pad(height, 1, mode='edge')
    x = (a[1:-1,:-2] - a[1:-1,2:]) * 1.85
    y = (a[:-2,1:-1] - a[2:,1:-1]) * 1.85
    z = 1 / np.sqrt(x*x + y*y + 1)
    return np.stack((x*z, y*z, z), axis=-1)


def normal_map(im):
    """RGBA tangent-space approximation; right/down/out axes, original alpha."""
    im = im.convert('RGBA')
    rgb = np.rint((_normals(im)+1) * 127.5).clip(0,255).astype('uint8')
    out = Image.fromarray(rgb)
    out.putalpha(im.getchannel('A'))
    return out


def _grade(rgb, spec, t):
    keys = ('night','dawn','day','dusk')
    colors = ('#6477b9','#ffc99b','#ffffff','#ef987c')
    clock = spec.get('time','day')
    if isinstance(clock,str): clock = keys.index(clock)/4
    hour = ((clock + (t if spec.get('cycle') else 0)) % 1)*4
    i = int(hour); p = hour-i
    tint = _color(colors[i])*(1-p) + _color(colors[(i+1)%4])*p
    if 'season' in spec:
        # Select leafy greens using dominance rather than recolouring the sky.
        season = spec['season']
        target = {'spring':'#b4ec8e','summer':'#62c67e','autumn':'#ff953c','winter':'#89b6d4'}[season]
        green = (rgb[:,:,1] - np.maximum(rgb[:,:,0],rgb[:,:,2]))
        amount = np.clip(green/32,0,1)[:,:,None]*.91
        leaf = _color(spec.get('foliage',target)) * (rgb[:,:,1:2]+18)/190
        rgb += amount*(leaf-rgb)
        if season == 'winter':
            # Narrow bright ledges, restricted to top-facing vegetation.
            white = (green>18) & (green - np.vstack((green[:1],green[:-1]))>17)
            # Restrict snow caps to ledges, not isolated blades of grass.
            white &= np.pad(white[:,1:],((0,0),(0,1))) | np.pad(white[:,:-1],((0,0),(1,0)))
            rgb[white] = (210,231,248)
    return rgb * (tint/255) * (_color(spec.get('ambient','#ffffff'))/255)


def _blockers(shapes, size):
    mask = Image.new('L',size); d = ImageDraw.Draw(mask); polys=[]
    for poly in shapes:
        pts=[tuple(point) for point in poly]
        if not 3 <= len(pts) <= 256: raise ValueError('blocker needs 3..256 vertices')
        d.polygon(pts,255); polys.append(pts)
    return polys, np.asarray(mask)>0


def _cast(size, blockers, x,y,r):
    # Extrude polygon edges away from the source. Keep the caster itself lit.
    polys,inside=blockers
    shade=Image.new('L',size); d=ImageDraw.Draw(shade)
    for poly in polys:
        def project(p):
            u,v=p; k=3*r/max(.01,hypot(u-x,v-y))
            return round(u+(u-x)*k), round(v+(v-y)*k)
        for a,b in zip(poly,poly[1:]+poly[:1]):
            d.polygon([a,b,project(b),project(a)],255)
    return (np.asarray(shade)>0) & ~inside


def _illuminate(im, spec, base, t):
    rgb=np.asarray(im.convert('RGB'),np.float32)
    result=_grade(rgb.copy(),spec,t)
    w,h=im.size
    # Painted receiver shadows before local light; masks use the full canvas.
    for shadow in spec.get('shadows',[]):
        if 'mask' in shadow:
            src=_png(base,shadow['mask'],im.size)
            mask=src.getchannel('A') if src.getchannel('A').getextrema()[0]<255 else src.convert('L')
        else:
            mask=Image.new('L',im.size); d=ImageDraw.Draw(mask)
            if 'ellipse' in shadow: d.ellipse(shadow['ellipse'],255)
            else: d.polygon([tuple(p) for p in shadow['polygon']],255)
        opacity=_range(shadow.get('opacity',.5),0,1,'opacity')
        a=np.asarray(mask,np.float32)[:,:,None]*(opacity/255)
        result *= 1-a*(1-_color(shadow.get('color','#201332'))/255)
    lights=spec.get('lights',[])
    if not lights:
        return result
    if len(lights)>64: raise ValueError('limit: 64 lights')
    if 'normal' in spec:
        src=_png(base,spec['normal'],im.size)
        normals=np.asarray(src.convert('RGB'),np.float32)/127.5-1
    else: normals=_normals(im)
    blocks=_blockers(spec['blockers'],im.size) if spec.get('blockers') else None
    for index,lamp in enumerate(lights):
        x,y=lamp['at']; r=_range(lamp.get('radius',32),1,8192,'radius')
        path=lamp.get('motion',[[0,0]])
        if not path: raise ValueError('empty light motion')
        phase=(t+lamp.get('phase',0))%1; u=phase*len(path); j=int(u)
        dx,dy=[a+(b-a)*(u-j) for a,b in zip(path[j],path[(j+1)%len(path)])]
        x,y=round(x+dx),round(y+dy)
        left,right=max(0,int(x-r)),min(w,int(x+r+1)); top,bottom=max(0,int(y-r)),min(h,int(y+r+1))
        if right<=left or bottom<=top: continue
        roi=np.s_[top:bottom,left:right]
        yy,xx=np.ogrid[top:bottom,left:right]; xx=(x-xx).astype(np.float32); yy=(y-yy).astype(np.float32)
        d2=xx*xx+yy*yy
        power=lamp.get('power',1)
        wobble=lamp.get('flicker',0)
        power*=1+wobble*(.6*sin(tau*3*phase+index)+.4*sin(tau*5*phase))
        z=max(1,lamp.get('height',r*.45)); n=normals[roi]
        dot=(xx*n[:,:,0]+yy*n[:,:,1]+z*n[:,:,2])/np.sqrt(d2+z*z)
        f=np.maximum(0,1-np.sqrt(d2)/r)*(.28+.72*np.maximum(0,dot))
        steps=_range(lamp.get('steps',7),1,256,'steps')
        # Ordered transitions avoid both concentric bands and temporal noise.
        bayer=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],np.float32)
        amount=_range(lamp.get('dither',.5),0,1,'dither')
        threshold=.5+(bayer[np.arange(top,bottom)[:,None]%4,np.arange(left,right)%4]-7.5)*(amount/16)
        f=np.floor(f*steps+threshold)/steps
        if blocks and lamp.get('cast',True):
            f[_cast(im.size,blocks,x,y,r)[roi]]*=.12
        color=_color(lamp.get('color','#ffcc83'))
        result[roi]+=f[:,:,None]*power*color*(.28+rgb[roi]/255)
    return result


def _plants(im,spec,t,rng):
    d=ImageDraw.Draw(im)
    x,y=spec['at']; length=spec.get('width',24); h=spec.get('height',12)
    shades=spec.get('colors',['#15383a','#296254','#6fa550','#ced460'])
    if len(shades)<2: raise ValueError('plants need 2 or more colours')
    for i in range(_range(spec.get('count',24),0,4096,'count')):
        a=x+rng.randrange(max(1,length)); b=y-rng.randrange(3)
        sway=spec.get('wind',3)*sin(t*tau+a*.13); bend=round(rng.uniform(-4,4)+sway)
        height=round(h*rng.uniform(.45,1.1)); k=rng.randrange(len(shades)-1)
        d.polygon([(a-1,b),(a+1,b),(a+bend,b-height)],shades[k])
        d.line((a,b-1,a+bend,b-height),shades[k+1])
        if 'flower' in spec and i%5==1:
            d.line((a+bend-1,b-height,a+bend+1,b-height),spec['flower'])


def _effect(im,spec,t,seed):
    kind=spec['type']; rng=Random(seed); x,y=spec['at']; h=spec.get('height',26)
    part=Image.new('RGBA',im.size); d=ImageDraw.Draw(part)
    defaults={'smoke':['#696471','#a19baa','#c8c6cd'],
              'fire':['#fff1ab','#ff962f','#e94a28','#9a2934'],
              'magic':['#92e7ff','#8a7bfe','#ffcbfc','#e5fff5']}
    colors=[tuple(map(int,_color(c))) for c in spec.get('colors',defaults[kind])]
    if not colors: raise ValueError('effect needs colours')
    count=_range(spec.get('count',30),0,4096,'count')
    for i in range(count):
        age=(rng.random()+t*spec.get('cycles',1))%1; wave=rng.random()*tau
        size=rng.uniform(.4,1); wind=spec.get('wind',0)*age
        spread=spec.get('width',12); dx=rng.uniform(-.5,.5)*spread
        if kind=='magic':
            a=age*tau
            u=round(x+spread*size*cos(a)); v=round(y+h*size*sin(a)+wind)
            c=colors[i%len(colors)]
            if sin(a+wave)>.8:
                d.line((u-1,v,u+1,v),c); d.line((u,v-2,u,v+2),c)
            else: d.point((u,v),c)
            continue
        u=round(x+dx*(1-age)+wind+sin(wave+age*7)*spread*.16)
        v=round(y-h*age*size); c=colors[int(age*len(colors))]
        if kind=='smoke':
            radius=max(1,round(spread*size*(.18+.42*age)))
            d.ellipse((u-radius,v-radius,u+radius,v+radius),(*c,int((1-age)*108)))
        else:
            radius=max(0,round(spread*.25*(1-age)**2))
            if age>.74: d.point((u,v),c)
            else: d.polygon([(u-radius,v),(u+radius,v),(u,v-2-radius*2)],c)
    im.alpha_composite(part)


def _reflect(im,spec,t,seed):
    w,h=im.size; y=_range(spec['y'],1,h-1,'water y')
    left,right=spec.get('span',[0,w]); depth=spec.get('depth',h-y)
    if not (0<=left<right<=w and 1<=depth<=h-y): raise ValueError('water outside canvas')
    color=_color(spec.get('color','#15364f')); amount=_range(spec.get('mix',.52),0,1,'mix')
    rng=Random(seed); data=np.asarray(im,np.float32); a=np.arange(depth); width=right-left
    wave=spec.get('wave',4); phase=t*tau
    offsets=np.rint(wave*(.35+.65*a/depth)*(np.sin(a*1.6+phase)+.36*np.sin(a*.35-phase*2))).astype(int)
    rows=np.maximum(0,y-1-np.rint(a*spec.get('stretch',1.7)).astype(int))
    columns=np.clip(np.arange(left,right)+offsets[:,None],0,w-1)
    source=data[rows[:,None],columns]
    strength=source[:,:,3:4]*(amount/255)
    band=np.rint(color*(1-strength)+source[:,:,:3]*strength).astype('uint8')
    water=Image.fromarray(band); d=ImageDraw.Draw(water)
    for i in range(width*depth//110):
        b=rng.randrange(depth); a=rng.randrange(width)+offsets[b]
        d.line((a,b,a+rng.randrange(1,12),b),spec.get('glint','#649eb0'))
    im.paste(water,(left,y))


def apply(im,spec,seed,t,base):
    """Render a copy, preserving alpha except generated geometry/particles/water."""
    out=im.convert('RGBA'); t=t%1
    if not spec: return out
    for i,plant in enumerate(spec.get('plants',[])):
        _plants(out,plant,t,Random(seed+i))
    rgb=_illuminate(out,spec,base,t)
    rgb[np.asarray(out.getchannel('A'))==0]=0
    lit=Image.fromarray(rgb.clip(0,255).round().astype('uint8'))
    lit.putalpha(out.getchannel('A'))
    for i,effect in enumerate(spec.get('effects',[])):
        _effect(lit,effect,t,seed+i)
    if 'water' in spec: _reflect(lit,spec['water'],t,seed)
    return lit
