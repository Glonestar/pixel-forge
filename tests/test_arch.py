import sys, unittest, json, tempfile
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'forge'))
from pf_arch import render
BASE=ROOT/'templates/arch'


class Architecture(unittest.TestCase):
    def test_levels(self):
        masks=set(); counts={}
        for r in json.loads((BASE/'lodges.json').read_text()):
            layer=r['layers'][0]; im=render(layer,r['size'],r['seed'],0,BASE)
            self.assertEqual(im.mode,'RGBA'); self.assertEqual(im.size,(128,128))
            self.assertEqual(im.tobytes(),render(layer,r['size'],r['seed'],1,BASE).tobytes())
            a=im.getchannel('A'); self.assertEqual({v for _,v in a.getcolors()},{0,255}); masks.add(a.tobytes())
            x,y,X,Y=a.getbbox(); self.assertGreater(min(x,y,128-X),0); self.assertEqual(Y,125)
            counts.setdefault(layer['style'],[]).append(a.histogram()[255])
        self.assertEqual(len(masks),9)
        for a,b,c in counts.values(): self.assertTrue(a<b<c)

    def test_custom(self):
        l={'blueprint':'pier.blueprint.json','level':1}; a=render(l,(96,80),1,0,BASE)
        b=render(dict(l,level=2),(96,80),1,0,BASE)
        self.assertLess(a.getchannel('A').histogram()[255],b.getchannel('A').histogram()[255])
        self.assertEqual(a.getpixel((8,46))[3],0); self.assertEqual(b.getpixel((8,46))[3],255)
        c=render(dict(l,level=2,omit=['lamp']),(96,80),1,0,BASE); self.assertNotEqual(b.tobytes(),c.tobytes())

    def test_replacement_and_png(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder);Image.new('RGBA',(3,3),'red').save(path/'local.png')
            active={'style':'fjord','library':{'fjord.crest':{'file':'local.png'}}}
            a=render(active,(128,128),0,0,path);self.assertEqual(a.getpixel((63,124)),(255,0,0,255))
            self.assertEqual(a.getpixel((63,64))[3],0)

    def test_geometry(self):
        spec={'size':[256,128],'style':'orbital','level':2}
        im=render(spec,(640,360),0,0,BASE);self.assertEqual(im.size,(256,128))
        self.assertEqual(im.crop((64,0,192,128)).tobytes(),render(dict(spec,size=[128,128]),(128,128),0,0,BASE).tobytes())
        self.assertNotEqual(im.tobytes(),render(spec,(640,360),0,.5,BASE).tobytes())

    def test_invalid(self):
        for spec in [{'style':'not-real'},{'level':4},{'parts':[{'use':'bad','at':[0,0]}]},{'size':[0,0]}]:
            with self.assertRaises(ValueError):render(spec,(128,128),0,0,BASE)

if __name__=='__main__':unittest.main()
