"""Pixel Forge Studio: declarative layers, cutout animation and dependable exports."""
from pathlib import Path
from random import Random
from math import sin, tau, ceil, sqrt
import re, json
import numpy as np
from PIL import Image, ImageDraw, ImageColor, ImageFilter, ImageOps
from pf_world import WORLDS, world
from pf_cast import CAST, draw


def ident(name):
    if not isinstance(name,str) or not re.fullmatch('[a-zA-Z0-9_-]{1,64}',name):
        raise ValueError(f'invalid identifier: {name!r}')
    return name


def canvas(size):
    w,h=size
    if not all(type(x)==int and 1<=x<=2048 for x in (w,h)):
        raise ValueError('each dimension must be 1..2048 px')
    return Image.new('RGBA',(w,h))


def from_png(path):
    with Image.open(path) as src:
        if src.format!='PNG' or max(src.size)>8192 or src.width*src.height>16777216:
            raise ValueError('expected a PNG of at most 16 megapixels')
        return src.convert('RGBA')


def swatches(path):
    a=np.asarray(from_png(path)); rgb=a[a[:,:,3]>0,:3]
    if not len(rgb): raise ValueError('empty reference palette')
    # Sample visible colours only, excluding transparent padding.
    q=Image.fromarray(rgb[::max(1,len(rgb)//65536)].reshape(-1,1,3)).quantize(32)
    return sorted(c for _,c in q.convert('RGB').getcolors(32))


def remap(im,palette):
    if not palette: return im
    rgb=[ImageColor.getrgb(c) if isinstance(c,str) else tuple(c) for c in palette]
    if len(rgb)>256 or any(len(c)!=3 for c in rgb): raise ValueError('use 1..256 RGB colours')
    guide=Image.new('P',(1,1)); guide.putpalette(bytes(v for i in range(256) for v in rgb[i%len(rgb)]))
    out=im.convert('RGB').quantize(palette=guide,dither=Image.Dither.NONE).convert('RGB')
    out.putalpha(im.getchannel('A')); return out


def particles(kind,size,seed,t,count):
    im=canvas(size); d=ImageDraw.Draw(im); rng=Random(seed); w,h=size
    if kind not in ('rain','snow','fireflies','leaves','stars'): raise ValueError('unknown effect: '+kind)
    if not 0<=count<=10000: raise ValueError('particle count must be 0..10000')
    for i in range(count):
        x,y=rng.randrange(w),rng.randrange(h); z=rng.randrange(1,4); a=tau*(t+rng.random())
        if kind=='rain':
            x=(x-round(w*t))%w; y=(y+round(h*t*z))%h
            d.line((x,y,x-2*z,y+4*z),(183,218,244,40*z))
        elif kind in ('snow','leaves'):
            x=(x+round(3*z*sin(a)))%w; y=(y+round(h*t))%h
            if kind=='leaves': d.line((x,y,x+z,y+round(2*sin(a))),'#eaa154' if z>1 else '#c25945')
            else: d.line((x,y,x+z//2,y),(224,245,255,55+62*z))
        else:
            if kind=='fireflies': x+=round(6*sin(a)); y+=round(4*sin(2*a))
            c=(255,235,122) if kind=='fireflies' else (193,225,255)
            if sin(a)>.8: d.line((x-1,y,x+1,y),(*c,116)); d.line((x,y-1,x,y+1),(*c,116))
            d.point((x,y),(*c,int(135+120*sin(a))))
    return im


def artwork(layer,size,seed,t,base):
    kind=layer['type']
    if kind=='rig':
        import pf_rig
        return pf_rig.render(layer,size,seed,t,base)
    if kind=='architecture':
        import pf_arch
        return pf_arch.render(layer,size,seed,t,base)
    if kind=='sprite': return draw(layer['key'],seed,t).convert('RGBA')
    if kind=='nine':
        src=from_png(base/layer['file']) if 'file' in layer else draw(layer.get('key','panel'),seed,t)
        dst=canvas(layer['size']); m=layer['border']
        if m<1 or min(*src.size,*dst.size)<=2*m: raise ValueError('nine-slice border too wide')
        def spans(a,b):
            return [(0,m,0,m),(m,a-m,m,b-m),(a-m,a,b-m,b)]
        for x,X,u,U in spans(src.width,dst.width):
            for y,Y,v,V in spans(src.height,dst.height):
                dst.paste(src.crop((x,y,X,Y)).resize((U-u,V-v),Image.Resampling.NEAREST),(u,v))
        return dst
    if kind=='png':
        src=from_png(base/layer['file']); n=layer.get('strip',1)
        if not 1<=n<=src.width or src.width%n: raise ValueError('strip must divide width')
        x=int(n*t)*(src.width//n); return src.crop((x,0,x+src.width//n,src.height))
    if kind=='effect': return particles(layer['key'],size,seed,t,layer.get('count',60))
    if kind=='grid':
        anim=layer.get('frames_rows')
        rows=anim[int(t*len(anim))] if anim else layer['rows']
        w=len(rows[0]); im=canvas((w,len(rows)))
        if any(len(row)!=w for row in rows): raise ValueError('unequal pixel grid rows')
        for y,row in enumerate(rows):
            for x,c in enumerate(row):
                if c!='.': im.putpixel((x,y),ImageColor.getcolor(layer['colors'][c],'RGBA'))
        return im
    im=canvas(layer.get('size',size)); d=ImageDraw.Draw(im)
    if kind=='paint':
        for op,points,color,*opts in layer['ops']:
            if op=='poly': d.polygon(points,color)
            elif op=='line': d.line(points,color,width=opts[0] if opts else 1)
            elif op=='rect': d.rectangle(points,color)
            elif op=='oval': d.ellipse(points,color)
            elif op=='dot': d.point(points,color)
            else: raise ValueError('unknown brush: '+op)
    elif kind=='solid': d.rectangle((0,0,*im.size),layer['color'])
    else: raise ValueError('unknown layer type: '+kind)
    return im


def place(spec,size,seed,t,base):
    t=(t*spec.get('cycles',1)+spec.get('phase',0))%1
    im=artwork(spec,size,spec.get('seed',seed),t,base)
    if spec.get('flip'): im=ImageOps.mirror(im)
    if 'outline' in spec:
        src=ImageOps.expand(im,1); im=Image.new('RGBA',src.size,spec['outline'])
        im.putalpha(src.getchannel('A').filter(ImageFilter.MaxFilter(3))); im.alpha_composite(src)
    scale=spec.get('scale',1)
    if type(scale)!=int or not 1<=scale<=16 or max(im.size)*scale>8192: raise ValueError('invalid integer scale')
    if scale!=1: im=im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)
    x,y=spec.get('at',[0,0]); anchor=spec.get('anchor','corner')
    if anchor=='feet': x-=im.width//2; y-=im.height
    elif anchor=='center': x-=im.width//2; y-=im.height//2
    elif isinstance(anchor,list): x-=anchor[0]; y-=anchor[1]
    elif anchor!='corner': raise ValueError('invalid anchor')
    def tween(track):
        p=t*len(track); i=int(p)
        return [round(a+(b-a)*(p-i)) for a,b in zip(track[i],track[(i+1)%len(track)])]
    dx,dy=tween(spec.get('motion',[[0,0]]))
    if 'angles' in spec:
        angle,=tween([[v] for v in spec['angles']])
        px,py=spec.get('pivot',[im.width//2,im.height//2]); radius=ceil(max(px,im.width-px,py,im.height-py)*1.415)
        if radius>2048 or min(px,py)<0: raise ValueError('pivot exceeds rotation budget')
        padded=Image.new('RGBA',(2*radius,2*radius)); padded.paste(im,(radius-px,radius-py))
        im=padded.rotate(angle,Image.Resampling.NEAREST); x+=px-radius; y+=py-radius
    opacity=spec.get('opacity',255)
    if not 0<=opacity<=255: raise ValueError('opacity must be 0..255')
    if opacity!=255: im.putalpha(im.getchannel('A').point(lambda v:round(v*opacity/255)))
    out=canvas(size); out.alpha_composite(im,(x+dx,y+dy)); return out


def layers(recipe,t,base):
    size=tuple(recipe['size']); seed=recipe.get('seed',0)
    scene={}
    if 'world' in recipe:
        if size[0]<128 or size[1]<96: raise ValueError('world minimum is 128x96')
        scene=world(recipe['world'],size,seed,t)
    hidden=set(recipe.get('hide',[]))
    if hidden-scene.keys(): raise ValueError('unknown hidden layers: '+str(sorted(hidden-scene.keys())))
    groups={}
    for i,layer in enumerate(recipe.get('layers',[])):
        before=layer.get('before')
        if before is not None and before not in scene: raise ValueError(f'unknown world layer: {before}')
        groups.setdefault(before,[]).append((i,layer))
    for key in [*scene,None]:
        for i,layer in groups.get(key,[]):
            yield layer.get('name',f'layer_{i}'),place(layer,size,seed+i,t,base)
        if key is not None and key not in hidden: yield key,scene[key]


def export(recipe,out,base,style=None):
    import pf_project
    name=ident(recipe['name']); target=out/name; dest=target/'layers'; dest.mkdir(parents=True,exist_ok=True)
    w,h=recipe['size']; n=recipe.get('frames',1); ms=recipe.get('ms',120)
    if not 1<=n<=128 or w*h*n>16777216 or not 10<=ms<=60000: raise ValueError('invalid duration or frame budget')
    canvas((w,h)); cols=min(n,4096//w,max(1,ceil(sqrt(n*h/w))))
    atlas=Image.new('RGBA',(cols*w,ceil(n/cols)*h)); rects=[]; order=[]; previews=[]; warnings=[]
    for i in range(n):
        final=canvas((w,h)); seen=set()
        for key,img in layers(recipe,i/n,base):
            ident(key)
            if key in seen: raise ValueError(f'duplicate layer: {key}')
            if img.size!=(w,h): raise ValueError('bad layer dimensions: '+key)
            seen.add(key); img=remap(img,recipe.get('palette')); final.alpha_composite(img)
            if i==0:
                rel=f'layers/{len(order):02}_{key}.png'; img.save(target/rel); order.append(rel)
        if not seen: raise ValueError('empty recipe')
        if i==0 and recipe.get('normal_map'):
            import pf_env
            pf_env.normal_map(final).save(target/'normal.png')
        if recipe.get('environment'):
            import pf_env
            if i==0: final.save(target/'unlit.png')
            final=pf_env.apply(final,recipe['environment'],recipe.get('seed',0),i/n,base)
        if not final.getbbox(): warnings.append(f'empty frame {i}')
        x=i%cols*w; y=i//cols*h; atlas.paste(final,(x,y)); rects.append(dict(x=x,y=y,w=w,h=h,ms=ms))
        if i==0: final.save(target/'first.png')
        bg=Image.new('RGBA',(w,h),'#222538'); bg.alpha_composite(final); previews.append(bg.convert('RGB'))
    atlas.save(target/'sheet.png')
    if n>1:
        previews[0].save(target/'preview.gif',save_all=True,append_images=previews[1:],duration=ms,loop=0,disposal=2)
    info={'image':'sheet.png','anchor':recipe.get('anchor',[w//2,h]),'frames':rects,'first_frame_bottom_to_top':order,'warnings':warnings}
    if recipe.get('environment'): info['layers_reconstruct']='unlit.png'
    if recipe.get('normal_map'): info['normal']='normal.png'
    audit=pf_project.quality(atlas,rects,style)
    info['quality']='quality.json'
    if style: info['project']=style['id']
    for key,obj in [('sheet',info),('recipe',recipe),('quality',audit)]: (target/(key+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')
    print(name,w,h,n,'frames',*warnings); return info


def preset(name):
    if name in WORLDS: return dict(name=name,size=[320,180],world=name)
    if name not in CAST: raise ValueError('unknown preset: '+name+'; use --studio list')
    w,h,n,ms=CAST[name]
    return dict(name=name,size=[w,h],frames=n,ms=ms,layers=[dict(type='sprite',key=name,at=[w//2,h],anchor='feet')])


def run(args):
    source=args.studio; base=Path.cwd(); out=Path(args.out)
    if source=='list':
        print('worlds:',*WORLDS); print('sprites (w,h,frames,ms):',CAST); return 0
    if source.lower().endswith('.json'):
        path=Path(source).resolve(); base=path.parent; obj=json.loads(path.read_text(encoding='utf-8-sig'))
        recipes=obj if isinstance(obj,list) else [obj]
    else:
        recipes=[preset(k) for k in ([*WORLDS,*CAST] if source=='all' else source.split(','))]
    if not recipes or not all(isinstance(r,dict) for r in recipes): raise ValueError('expected recipe object(s)')
    import pf_project
    profile=getattr(args,'project',None)
    if not profile and source.lower().endswith('.json') and (base/'pixel-forge.style.json').is_file():
        profile=base/'pixel-forge.style.json'
    style=pf_project.load(profile) if profile else None
    if style:
        recipes=[pf_project.resolve(r,style,base) for r in recipes]
        out=out/ident(style['id'])
    names=[ident(r['name']) for r in recipes]
    if len(set(k.lower() for k in names))!=len(names): raise ValueError('duplicate output names')
    palette=swatches(args.palette_from) if args.palette_from else None
    page=['<!doctype html><meta charset=utf-8><title>Pixel Forge Studio</title><style>body{background:#131624;color:#ffda9e;font:16px monospace}main{display:flex;flex-wrap:wrap;gap:16px}article{padding:16px;background:#222538}img{image-rendering:pixelated;max-width:88vw;height:auto}a{color:#a3e6dd}</style><h1>Pixel Forge · Studio</h1><main>']
    for r in recipes:
        if args.seed is not None: r['seed']=args.seed
        if args.frames is not None: r['frames']=args.frames
        if args.size:
            r['size']=list(map(int,args.size.lower().split('x')))
            if not source.lower().endswith('.json') and 'world' not in r:
                w,h=r['size']; r['layers'][0]['at']=[w//2,h]
        if palette: r['palette']=palette
        if getattr(args,'normal_map',False): r['normal_map']=True
        info=export(r,out,base,style); k=r['name']; n=len(info['frames']); w,h=r['size']
        src='preview.gif' if n>1 else 'first.png'; zoom=max(1,min(8,640//w,400//h))
        page.append(f'<article><img width={w*zoom} src="{k}/{src}"><p>{k} · {w}×{h} · {n}f　<a href="{k}/sheet.png">PNG</a>　<a href="{k}/sheet.json">JSON</a></p></article>')
    (out/'studio.html').write_text('\n'.join(page+['</main>']),encoding='utf8'); return 0
