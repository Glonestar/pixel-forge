"""Pixel Forge: local-space cutout rig, analytic two-link IK and travelling companions."""
from math import sin, cos, radians, degrees, atan2, acos, hypot, tau, isfinite
from pathlib import Path
from PIL import Image, ImageDraw, ImageColor

SIZES={'human':(64,72),'quadruped':(104,76),'mounted':(108,112)}


def _track(value,t):
    if not isinstance(value,list): return float(value)
    if not value: raise ValueError('Empty angle track')
    u=t%1*len(value); i=int(u)
    return value[i]+(value[(i+1)%len(value)]-value[i])*(u-i)


def _point(value,t):
    if len(value) and isinstance(value[0],(tuple,list)):
        return tuple(_track([p[i] for p in value],t) for i in range(2))
    x,y=value
    return x,y


def _add(p,offset,angle=0):
    x,y=p; u,v=offset; c=cos(radians(angle)); s=sin(radians(angle))
    return x+c*u-s*v,y+s*u+c*v


def ik2(origin,target,a,b,bend=1):
    """Return two absolute angles in clockwise screen degrees. Clamp to reachable annulus."""
    if a<=0 or b<=0 or bend not in (-1,1): raise ValueError('IK requires positive lengths and bend +/-1')
    x=target[0]-origin[0]; y=target[1]-origin[1]
    d=min(a+b,max(abs(a-b),hypot(x,y)))
    direction=atan2(y,x)
    if not d: return 90*bend,-90*bend
    def tri(k): return acos(min(1,max(-1,k)))
    base=direction+bend*tri((a*a+d*d-b*b)/(2*a*d))
    end=direction-bend*tri((b*b+d*d-a*a)/(2*b*d))
    return degrees(base),degrees(end)


def solve(bones,t):
    """Absolute pose by name: (base_xy, tip_xy, clockwise angle). Order independent."""
    if not 1<=len(bones)<=256: raise ValueError('Use 1..256 bones')
    nodes={b['id']:b for b in bones}
    if len(nodes)!=len(bones): raise ValueError('Duplicate bone id')
    poses={}; busy=set(); overrides={}
    def walk(key):
        if key in poses: return poses[key]
        if key in busy: raise ValueError(f'Bone cycle at {key}')
        busy.add(key); b=nodes[key]; parent=b.get('parent'); anchor=(0,0); heading=0
        if parent is not None:
            start,end,heading=walk(parent); anchor=start if b.get('joint')=='start' else end
        origin=_add(anchor,_point(b.get('offset',(0,0)),t),heading)
        theta=(0 if b.get('absolute') else heading)+_track(b.get('angle',0),t)
        length=b.get('length',0)
        if length<0: raise ValueError('Negative bone length')
        if 'ik' in b:
            if key in overrides: raise ValueError('Overlapping IK constraints')
            constraint=b['ik']; child=nodes[constraint['child']]
            if child.get('parent')!=key or 'offset' in child or child.get('joint')=='start':
                raise ValueError('IK child must attach directly at parent tip')
            target=_point(constraint['target'],t)
            theta,overrides[child['id']]=ik2(origin,target,length,child['length'],constraint.get('bend',1))
        theta=overrides.get(key,theta)
        if not all(map(isfinite,(*origin,length,theta))): raise ValueError('Non-finite pose')
        poses[key]=(origin,_add(origin,(length,0),theta),theta); busy.remove(key)
        return poses[key]
    for name in nodes: walk(name)
    return poses


PALETTE=dict(ink='#1a192d',shade='#383049',boot='#663e40',leather='#9b5843',tan='#e7995b',
             gold='#ffc55a',light='#fff0b1',skin='#ffc283',hair='#7f3744',dark='#17364a',
             cloth='#176374',trim='#33ab9e',edge='#87e1c1',scarf='#ca3f45',red='#ff7952',
             mane='#472b3b',coat='#ae5241',chest='#dc7844',sock='#f1cca1')


def _part(im,pose,part,colors,base):
    origin,_,a=pose
    if not part: return
    def point(v): return tuple(map(round,_add(origin,v,a)))
    def color(c): return colors.get(c,c)
    d=ImageDraw.Draw(im)
    if 'file' in part:
        with Image.open(Path(base)/part['file']) as src:
            if src.format!='PNG' or max(src.size)>1024: raise ValueError('Rig part must be a PNG <=1024px')
            img=src.convert('RGBA')
        px,py=part.get('pivot',(0,0)); u,v=origin
        c=cos(radians(a)); s=sin(radians(a))
        quad=(c,s,px-c*u-s*v,-s,c,py+s*u-c*v)
        im.alpha_composite(img.transform(im.size,Image.Transform.AFFINE,quad,Image.Resampling.NEAREST))
    for op,c,*data in part.get('ops',[]):
        c=color(c)
        if op=='dot': d.point(point(data),c)
        elif op=='disc':
            x,y=point(data[:2]); r=data[2]; d.ellipse((x-r,y-r,x+r,y+r),c)
        elif op in ('line','poly'):
            width=data.pop(0) if op=='line' else 0
            if len(data)%2: raise ValueError('Incomplete point')
            pts=[point(pair) for pair in zip(data[::2],data[1::2])]
            if width: d.line(pts,c,width,joint='curve')
            else: d.polygon(pts,c)
        else: raise ValueError('Unknown rig brush: '+op)


def _rod(n,width,mid,top):
    return dict(ops=[('line','ink',width+2,0,0,n,0),('disc','ink',n,0,width//2+1),
                     ('line',mid,width,0,0,n,0),('disc',mid,n,0,width//2),
                     ('line',top,1,1,-width//3,n-2,-width//3)])


def _body(layer,w,h,t):
    mode=layer['preset']; mount=mode=='mounted'; horse=mode!='human'; cx=w//2; floor=h-3
    idle=layer.get('action')=='idle'; wave=sin(tau*t); bounce=sin(tau*2*t)
    bones=[]
    def bone(name,z,parent=None,offset=None,part=None,**kw):
        b=dict(id=name,z=z,parent=parent,part=part,**kw)
        if offset is not None: b['offset']=offset
        bones.append(b)
    def step(p,stride,lift):
        p%=1
        if idle: return 0,0
        return (stride*(1-4*p),0) if p<.5 else (stride*(4*p-3),-lift*sin(tau*(p-.5)))
    if horse:
        x=cx-3; y=floor-32+(wave if idle else 1.5*bounce)
        bone('back',0,offset=(x,y),part=dict(ops=[
            ('poly','ink',-24,-7,-18,-12,11,-10,20,-15,26,-3,22,7,16,10,-13,11,-23,7,-26,0),
            ('poly','coat',-23,-6,-17,-11,12,-9,20,-13,24,-2,20,6,14,9,-13,10,-22,6,-24,0),
            ('poly','chest',-22,-5,-16,-10,12,-8,19,-12,21,-2,10,3,-11,3,-17,0,-23,1),
            ('line','tan',2,-20,-6,-16,-9,-10,-8),('line','leather',2,-16,7,-10,9,12,8),
            ('poly','ink',-15,-10,10,-10,9,3,0,9,-12,5),('poly','cloth',-14,-9,9,-9,8,2,0,7,-11,4),
            ('line','gold',1,-12,-4,-10,3,0,6,7,2,8,-5),('poly','edge',-4,0,-1,-3,2,0,-1,4),
            ('line','ink',5,-13,-11,9,-11),('line','boot',3,-13,-11,9,-11),('line','tan',1,-12,-12,7,-12)]))
        bone('tail',-3,'back',(-22,-6),angle=wave*10,part=dict(ops=[
            ('poly','ink',1,-1,-5,-3,-11,0,-16,11,-23,15,-17,15,-20,18,-11,17,-5,10,-3,4,1,3),
            ('poly','mane',0,0,-5,-2,-10,1,-15,12,-19,14,-14,14,-17,17,-11,16,-6,9,-4,3,0,2),
            ('line','hair',2,-4,0,-9,2,-13,11),('line','leather',1,-4,0,-9,3,-11,7)]))
        bone('neck',1,'back',(14,-7),angle=bounce*4,part=dict(ops=[
            ('poly','ink',-4,-6,-8,-10,-3,-11,-5,-17,3,-16,7,-22,18,-21,14,-5,10,8,5,12,-2,5),
            ('poly','mane',-2,-4,-6,-9,-1,-10,-3,-16,4,-15,8,-20,14,-20,4,-4),
            ('poly','coat',-1,1,3,-12,9,-19,16,-19,12,-4,9,6,5,10),
            ('poly','chest',3,-3,9,-16,15,-16,9,2,5,6),('line','tan',1,11,-12,9,-4,7,0),
            ('line','ink',3,-1,-2,10,4),('line','gold',1,0,-2,10,4),('disc','gold',8,3,2),('dot','light',8,2)]))
        bone('horse_head',2,'neck',(12,-18),angle=(wave if idle else bounce)*5,part=dict(ops=[
            ('poly','ink',-4,-3,-6,-11,0,-7,4,-11,5,-5,10,-2,17,8,15,12,10,12,2,6,-4,6,-6,0),
            ('poly','chest',-3,-2,-5,-9,0,-5,3,-9,4,-4,9,-1,15,8,14,10,10,10,1,4,-3,5,-5,0),
            ('poly','sock',5,-3,8,-1,15,8,14,10,10,10,9,7,10,5),('line','mane',3,-5,-2,0,-5,6,-4),
            ('line','ink',2,2,0,5,0),('dot','light',4,-1),('dot','ink',13,8),
            ('line','boot',2,-3,4,8,5,11,2),('disc','gold',2,4,1),('line','gold',1,8,5,11,2)]))
        for side in (0,1):
            for front in (0,1):
                root=16 if front else -17; key=('fore' if front else 'hind')+str(side)
                dx,dy=step(t+.5*side+.5*front+.08*front,10,8)
                target=(x+root+dx+2*side-1,floor-3+dy)
                z=4 if side else -5
                bone(key,z,'back',(root,2),length=15,ik=dict(child=key+'_shin',target=target,bend=(-1 if front else 1)),
                     part=_rod(15,7,'coat' if side else 'boot','chest' if side else 'leather'))
                bone(key+'_shin',z+1,key,length=16,part=_rod(16,4,'sock' if side else 'boot','tan' if side else 'leather'))
                bone(key+'_hoof',z+2,key+'_shin',absolute=True,part=dict(ops=[('poly','ink',-3,-2,2,-2,5,2,5,3,-3,3),('line','shade',2,-1,1,3,1)]))
        if not mount: return bones
    x=cx-5 if mount else cx; y=y-13 if mount else floor-25+(wave if idle else bounce*1.5)
    bone('hip',11,'back' if mount else None,(x-(cx-3),-13) if mount else (x,y))
    for side in (0,1):
        key='leg'+str(side); z=13 if side else (-6 if mount else 7)
        dx,dy=step(t+.5*side,9,7)
        target=(x+5,y+17) if mount else (x+dx,floor-3+dy)
        bone(key,z,'hip',(0,0),length=13,part=_rod(13,6,'shade','cloth' if side else 'dark'),ik=dict(child=key+'_calf',target=target,bend=-1))
        bone(key+'_calf',z+1,key,length=12,part=_rod(12,5,'boot','leather' if side else 'boot'))
        bone(key+'_boot',z+2,key+'_calf',absolute=True,part=dict(ops=[('poly','ink',-3,-3,2,-3,3,-1,7,0,7,3,-3,3),('line','leather',2,-2,0,4,1),('line','gold',1,-2,-2,2,-2)]))
    bone('cape',8,'hip',(-3,-16),angle=wave*6,part=dict(ops=[('poly','ink',2,0,-10,3,-16,10,-25,11,-19,14,-23,16,-13,19,-3,14,2,11),('poly','dark',0,2,-10,4,-15,11,-22,12,-16,14,-20,16,-13,18,-4,13),('poly','cloth',-2,3,-10,5,-15,11,-19,12,-12,13,-8,11),('line','trim',1,-4,3,-10,5,-14,10)]))
    bone('torso',12,'hip',(0,0),angle=5+2*wave,part=dict(ops=[
        ('poly','ink',-8,-17,-3,-22,5,-21,9,-15,6,-6,9,2,-1,5,-10,3,-6,-6),
        ('poly','cloth',-7,-16,-2,-21,4,-20,7,-15,5,-6,7,1,0,3,-8,2,-5,-6),
        ('poly','trim',-3,-17,5,-18,6,-14,3,-8,-2,-8),('line','edge',1,5,-14,3,-9),
        ('line','ink',4,-6,-4,6,-5),('line','boot',2,-6,-4,6,-5),('line','gold',2,1,-5,4,-5),('line','gold',1,-7,1,-1,2,6,0)]))
    bone('head',18,'torso',(2,-21),angle=-5+wave*2,part=dict(ops=[
        ('poly','ink',-11,-2,-9,-11,-3,-17,5,-17,10,-13,12,-7,9,-6,9,-1,4,3,-5,2),
        ('poly','cloth',-10,-3,-8,-11,-3,-16,5,-16,9,-12,11,-8,6,-8,-2,1),
        ('line','trim',3,-8,-9,-3,-14,4,-14,8,-11),('line','edge',1,-5,-13,-2,-15,4,-15),
        ('poly','ink',-5,-2,-1,-9,4,-12,10,-8,8,-6,8,-1,4,1),('poly','skin',-2,-3,0,-8,4,-10,8,-7,8,-2,4,0),
        ('line','hair',2,-2,-3,0,-8,5,-10),('line','ink',2,5,-6,5,-3),('dot','light',6,-6),
        ('poly','ink',-12,-11,-18,-19,-8,-16,-6,-10),('line','gold',2,-15,-17,-8,-12),('disc','gold',-8,-9,2),('dot','light',-8,-10),
        ('line','ink',6,-8,0,-2,2,7,0),('line','scarf',4,-8,0,-2,2,7,0),('line','red',1,-6,-1,0,1,7,-1)]))
    bone('ribbon',10,'torso',(-4,-19),angle=10*wave,part=dict(ops=[('poly','ink',0,-2,-8,-1,-17,-4,-14,1,-19,2,-9,5,0,3),('poly','scarf',0,-1,-8,0,-15,-3,-12,1,-16,2,-9,4,0,2),('line','red',1,-2,0,-8,1,-13,-1)]))
    for side in (0,1):
        key='arm'+str(side); z=16 if side else 9; swing=wave*3 if idle else 46*cos(tau*t)*(-1 if side else 1)
        bone(key,z,'torso',(-4+6*(1-side),-14),length=9,angle=67 if mount else 95+swing,
             part=_rod(9,5,'cloth' if side else 'dark','trim' if side else 'cloth'))
        bone(key+'_forearm',z+1,key,length=8,angle=-72 if mount else -35,part=_rod(8,4,'leather','tan'))
        bone(key+'_hand',z+1,key+'_forearm',part=dict(ops=[('disc','ink',0,0,3),('disc','boot',0,0,2),('line','tan',1,-1,-1,1,-1)]))
    if mount:
        pose=solve(bones,t)
        hand=pose['arm1_hand'][0]; bridle=_add(pose['horse_head'][0],(2,4),pose['horse_head'][2])
        u,v=bridle[0]-hand[0],bridle[1]-hand[1]
        bone('reins',15,offset=hand,part={'ops':[('line','ink',2,0,0,u*.48,v*.48+3,u,v),('line','tan',1,0,0,u*.48,v*.48+3,u,v)]})
    return bones


def render(layer,size,seed,t,base):
    """Render the local untransformed rig. Global placement is handled by Studio."""
    w,h=layer.get('size',size)
    if not all(type(x)==int and 1<=x<=2048 for x in (w,h)): raise ValueError('Rig canvas must be 1..2048')
    if 'bones' in layer: bones=layer['bones']
    elif layer.get('preset') in SIZES:
        if layer.get('action','walk') not in ('walk','idle'): raise ValueError('Use walk or idle')
        bones=_body(layer,w,h,t%1)
    else: raise ValueError('Expected bones or preset: human, quadruped, mounted')
    poses=solve(bones,t); parts=layer.get('parts',{}); colors={**PALETTE,**layer.get('colors',{})}
    known={b['id'] for b in bones}
    if set(parts)-known: raise ValueError('Unknown part: '+str(set(parts)-known))
    im=Image.new('RGBA',(w,h))
    for b in sorted(bones,key=lambda k:k.get('z',0)):
        key=b['id']; _part(im,poses[key],parts.get(key,b.get('part')),colors,base)
    return im
