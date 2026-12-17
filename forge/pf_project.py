"""Project-local art direction. No implicit cross-project assets or shared cache."""
import hashlib
import json
from pathlib import Path
from copy import deepcopy
import numpy as np
from PIL import Image, ImageColor


def read(path):
    return Path(path).read_text(encoding='utf-8-sig')


def load(path):
    path=Path(path).resolve()
    style=json.loads(read(path))
    for key in ('id','brief','view','silhouette','materials','motion'):
        if not isinstance(style.get(key),str) or not style[key].strip():
            raise ValueError('define project '+key)
    for key,value in style.get('colors',{}).items():
        ImageColor.getcolor(value,'RGBA')
    # Bind only project-local resources to this folder; placements stay in recipe space.
    for key,asset in style.get('assets',{}).items():
        if isinstance(asset,str): asset=json.loads(read(path.parent/asset))
        if not isinstance(asset,dict) or 'type' not in asset: raise ValueError('invalid asset '+key)
        if asset.get('file'): asset['file']=str((path.parent/asset['file']).resolve())
        style['assets'][key]=asset
    for key in ('references','avoid_shapes'):
        style[key]=[str((path.parent/p).resolve()) for p in style.get(key,[])]
    return style


def resolve(recipe,style,base=Path('.')):
    """Expand named art and style values. No expression evaluation or Python import."""
    out=deepcopy(recipe)
    tokens={**style.get('tokens',{}),**style.get('colors',{})}
    def expand(value):
        if isinstance(value,str) and value.startswith('$'):
            if value[1:] not in tokens: raise ValueError('unknown design token '+value)
            return deepcopy(tokens[value[1:]])
        if isinstance(value,list): return [expand(v) for v in value]
        if isinstance(value,dict): return {k:expand(v) for k,v in value.items()}
        return value
    if 'size' not in out: out['size']=style['size']
    if 'environment' not in out and 'environment' in style: out['environment']=style['environment']
    for i,layer in enumerate(out.get('layers',[])):
        if 'asset' in layer:
            key=layer['asset']
            if key not in style.get('assets',{}): raise ValueError('missing local asset '+key)
            out['layers'][i]={**style['assets'][key],**{k:v for k,v in layer.items() if k!='asset'}}
    out=expand(out)
    allowed=set(style.get('allow_presets',[]))
    def require(key):
        if key not in allowed: raise ValueError('project requires original art; explicitly allow preset '+key)
    if 'world' in out: require('world:'+out['world'])
    for layer in out.get('layers',[]):
        kind=layer['type']
        if kind=='sprite': require('sprite:'+layer['key'])
        if kind=='nine' and 'file' not in layer: require('sprite:'+layer.get('key','panel'))
        if kind=='rig' and not layer.get('bones'): require('rig:'+layer.get('preset','human'))
        if kind=='architecture':
            data=json.loads(read(base/layer['blueprint'])) if layer.get('blueprint') else {}
            family=layer.get('style',data.get('style','custom' if data or 'parts' in layer else 'fjord'))
            if family!='custom': require('architecture:'+family)
            library={**data.get('library',{}),**layer.get('library',{})}
            for part in data.get('parts',[])+layer.get('parts',[]):
                if part['use'] not in library: require('part:'+part['use'])
    out['project_id']=style['id']
    return out


def normalized_shape(im):
    a=im.getchannel('A').point(lambda x:255 if x>=128 else 0)
    box=a.getbbox()
    if not box or not im.getchannel('A').getextrema()[0]<128: return None
    return np.asarray(ImageOps_pad(a.crop(box)))>127


def ImageOps_pad(im):
    from PIL import ImageOps
    return ImageOps.pad(im,(64,64),method=Image.Resampling.NEAREST,color=0)


def sample(im):
    a=np.asarray(im.convert('RGBA')); rgb=a[a[:,:,3]>0,:3]
    if not len(rgb): return {'colors':0,'dominant':[]}
    q=Image.fromarray(rgb[::max(1,len(rgb)//16384)].reshape(-1,1,3)).quantize(8).convert('RGB')
    dominant=['#%02x%02x%02x'%c for _,c in sorted(q.getcolors(8),reverse=True)]
    return {'colors':len(np.unique(rgb.copy().view('V3'))), 'dominant':dominant}


def quality(atlas,rects,style=None):
    style=style or {}; rules=style.get('quality',{}); alerts=[]; hashes=[]; edges=[]; floors=[]; changes=[]
    prev=None
    for i,r in enumerate(rects):
        x,y,w,h=[r[k] for k in ('x','y','w','h')]
        im=atlas.crop((x,y,x+w,y+h)); box=im.getbbox()
        if i==0: first=im; stats=sample(first)
        if box:
            floors.append(box[3]); margin=min(box[0],box[1],w-box[2],h-box[3])
            if margin<rules.get('margin',0): edges.append(i)
        a=np.array(im); a[a[:,:,3]==0]=0
        hashes.append(hashlib.sha256(a.tobytes()).hexdigest())
        if prev is None: start=a
        else: changes.append(float(np.mean(np.any(prev!=a,axis=2))))
        prev=a
    changes.append(float(np.mean(np.any(start!=prev,axis=2))))
    unique=len(set(hashes)); drift=max(floors)-min(floors) if floors else 0
    if edges: alerts.append('margin violation: '+str(edges))
    if len(rects)>1 and unique==1: alerts.append('all frames identical')
    if len(rects)>2 and changes[-1]>max(.02,2.5*float(np.median(changes[:-1]))): alerts.append('possible loop jump')
    if drift>rules.get('floor_drift',h): alerts.append('baseline moves')
    if stats['colors']>rules.get('max_colors',16777216): alerts.append('first frame exceeds colour budget')
    reference=[]; matches=[]; shape=normalized_shape(first)
    for k in ['references','avoid_shapes']:
        for path in style.get(k,[]):
            with Image.open(path) as src: other=src.convert('RGBA')
            if k=='references': reference.append({'source':Path(path).name,**sample(other)})
            else:
                v=normalized_shape(other)
                if shape is None or v is None: continue
                iou=max(float((shape&p).sum()/(shape|p).sum()) for p in [v,v[:,::-1]])
                matches.append({'source':Path(path).name,'iou':round(iou,4)})
                if iou>=rules.get('similarity',.9): alerts.append('silhouette near '+Path(path).name)
    if style.get('colors') and stats['dominant']:
        colors=np.array([ImageColor.getcolor(c,'RGB') for c in style['colors'].values()]); dominant=np.array([ImageColor.getrgb(c) for c in stats['dominant']])
        delta=np.linalg.norm(dominant[:,None,:]-colors,axis=2).min(axis=1)
        stats['mean_token_distance']=round(float(delta.mean()),2)
        if stats['mean_token_distance']>rules.get('max_distance',442): alerts.append('palette drift')
    return dict(project=style.get('id'),first=stats,references=reference,shape_matches=matches,unique_frames=unique,frame_delta=[round(x,5) for x in changes],floor_drift=drift,alerts=alerts)
