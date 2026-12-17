from pathlib import Path
import math, json, sys, unittest
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'forge'))
import pf_rig as rig

class RigTests(unittest.TestCase):
    def test_ik(self):
        for a,b in [(9,4),(4,9),(6,6)]:
            for x,y in [(0,0),(5,9),(-6,2),(0,99),(1,0)]:
                for bend in (-1,1):
                    u,v=rig.ik2((0,0),(x,y),a,b,bend)
                    hand=rig._add(rig._add((0,0),(a,0),u),(b,0),v)
                    d=math.hypot(x,y); r=max(abs(a-b),min(a+b,d))
                    self.assertAlmostEqual(math.hypot(*hand),r,places=6)
                    if d:
                        self.assertAlmostEqual(hand[0],x*r/d,places=6)
                        self.assertAlmostEqual(hand[1],y*r/d,places=6)

    def test_hierarchy(self):
        bones=[dict(id='wrist',parent='forearm'),dict(id='forearm',parent='arm',length=4),
               dict(id='arm',offset=[2,2],length=3,ik=dict(child='forearm',target=[[5,6],[5,-2]]))]
        for t,p in [(0,(5,6)),(.5,(5,-2)),(1,(5,6))]:
            q=rig.solve(bones,t)['wrist'][0]; self.assertLess(math.dist(p,q),1e-6)
        pose=rig.solve([dict(id='root',length=4,angle=90),dict(id='tip',parent='root',offset=[1,0],angle=-90,length=3)],0)
        self.assertLess(math.dist(pose['tip'][1],(3,5)),1e-6)

    def test_reject(self):
        for bad in [[dict(id='x',parent='x')],[dict(id='u'),dict(id='u')],[dict(id='x',length=-1)]]:
            with self.assertRaises(ValueError): rig.solve(bad,0)

    def test_skins(self):
        layer=dict(bones=[dict(id='x',offset=[5,5])],parts={'x':{'ops':[['disc','gold',0,0,2]]}},colors={'gold':'#abcdef'})
        self.assertEqual(rig.render(layer,(10,10),0,0,ROOT).getpixel((5,5)),(171,205,239,255))
        from unittest.mock import patch
        layer['parts']['x']={'file':'skin.png','pivot':[1,1]}
        img=Image.new('RGBA',(3,3)); img.format='PNG'; img.putpixel((1,1),(1,2,3,255))
        with patch.object(Image,'open',return_value=img):
            self.assertEqual(rig.render(layer,(10,10),0,0,ROOT).getpixel((5,5)),(1,2,3,255))

    def test_recipes(self):
        path=ROOT/'templates/rig/showcase.json'
        for rec in json.loads(path.read_text(encoding='utf-8')):
            layer=rec['layers'][0]; n=rec['frames']; w,h=rec['size']
            frames=[rig.render(layer,(w,h),7,i/n,path.parent) for i in range(n+1)]
            self.assertEqual(frames[0].tobytes(),frames[-1].tobytes())
            self.assertEqual(len({f.tobytes() for f in frames}),n)
            for f in frames:
                x,y,r,b=f.getbbox(); self.assertTrue(0<x<r<w and 0<y<b<h)
                self.assertEqual(set(c for _,c in f.getchannel('A').getcolors()),{0,255})

    def test_idle(self):
        for preset,size in rig.SIZES.items():
            frames=[rig.render(dict(preset=preset,action='idle'),size,0,i/12,ROOT) for i in range(12)]
            self.assertGreater(len({f.tobytes() for f in frames}),1)
            self.assertEqual({f.getbbox()[3] for f in frames},{size[1]-2})

if __name__=='__main__': unittest.main()
