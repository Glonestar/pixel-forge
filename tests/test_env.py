import json, sys, tempfile, unittest
from pathlib import Path
from PIL import Image
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'forge'))
import pf_env as env


class Lighting(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.im=Image.new('RGBA',(48,32),(75,170,94,255))

    def apply(self,s,t=0): return env.apply(self.im,s,2,t,self.base)

    def test_normals(self):
        self.im.putpixel((1,1),(64,33,54,0))
        n=env.normal_map(self.im); self.assertEqual(n.getpixel((24,16)),(128,128,255,255))
        self.assertEqual(n.getpixel((1,1))[3],0); self.assertLess(n.getpixel((2,1))[0],128)
        n.save(self.base/'normal.png')
        lit=self.apply({'normal':'normal.png','lights':[{'at':[8,10]}]})
        self.assertEqual(lit.getchannel('A').tobytes(),self.im.getchannel('A').tobytes())

    def test_projection(self):
        spec={'lights':[{'at':[10,16],'radius':36,'steps':16}]}
        a=self.apply(spec); spec['blockers']=[[[15,12],[19,12],[19,20],[15,20]]]; b=self.apply(spec)
        self.assertLess(b.getpixel((24,16))[0],a.getpixel((24,16))[0]); self.assertEqual(a.getpixel((8,13)),b.getpixel((8,13)))
        self.assertEqual(a.getpixel((17,16)),b.getpixel((17,16)))
        mask=Image.new('L',self.im.size); mask.putpixel((5,5),255);mask.save(self.base/'mask.png')
        shadow=self.apply({'shadows':[{'mask':'mask.png'}]}); self.assertLess(shadow.getpixel((5,5))[0],75)
        self.assertEqual(shadow.getpixel((6,5))[0],75)

    def test_cycle(self):
        orig=self.im.tobytes()
        self.assertEqual(self.apply({}).tobytes(),orig)
        self.assertEqual(len({self.apply({'season':s}).tobytes() for s in ('winter','autumn','summer','spring')}),4)
        for spec in ([{'cycle':True},{'lights':[{'at':[3,3],'motion':[[0,0],[20,0]]}]},{'plants':[{'at':[0,30]}]}]+
                     [{'effects':[{'type':typ,'at':[24,26]}]} for typ in ['fire','smoke','magic']]):
            with self.subTest(spec=spec):
                self.assertEqual(self.apply(spec).tobytes(),self.apply(spec,1).tobytes())
                self.assertNotEqual(self.apply(spec).tobytes(),self.apply(spec,.25).tobytes())
        self.assertEqual(self.im.tobytes(),orig)

    def test_water(self):
        self.im.putpixel((4,12),(250,100,40,255))
        out=self.apply({'water':{'y':14,'depth':2,'span':[2,12],'wave':0,'mix':1,'stretch':1}})
        self.assertEqual(out.getpixel((4,15)),self.im.getpixel((4,12)))
        self.assertEqual(out.getpixel((1,15)),self.im.getpixel((1,15)))
        with self.assertRaises(ValueError): self.apply({'water':{'y':32}})
        with self.assertRaises(ValueError): self.apply({'lights':[{'at':[1,2],'radius':-1}]})

    def test_recipe(self):
        import studio
        src=ROOT/'templates/env/showcase.json'
        for r in json.loads(src.read_text(encoding='utf8')):
            r['frames']=2; studio.export(r,self.base,src.parent); dest=self.base/r['name']
            self.assertTrue((dest/'unlit.png').exists()); self.assertTrue((dest/'first.png').exists())
            if r.get('normal_map'): self.assertTrue((dest/'normal.png').exists())

if __name__=='__main__': unittest.main()
