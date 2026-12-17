"""Run with Python + numpy + Pillow; no game or external tools required."""
from pathlib import Path
import tempfile, sys, unittest, json
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'forge'))
import studio as st

class StudioTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.out=Path(tmp.name)

    def test_presets(self):
        for k in [*st.WORLDS,*st.CAST]:
            with self.subTest(key=k):
                r=st.preset(k); info=st.export(r,self.out,self.out); a=self.out/k
                im=st.canvas(r['size'])
                for path in info['first_frame_bottom_to_top']:
                    im.alpha_composite(st.from_png(a/path))
                self.assertEqual(im.tobytes(),st.from_png(a/'first.png').tobytes())
                self.assertTrue(im.getbbox()); self.assertFalse(info['warnings'])
                atlas=st.from_png(a/'sheet.png'); hashes=set()
                for frame in info['frames']:
                    x,y,w,h=[frame[c] for c in 'xywh']; self.assertLessEqual(x+w,atlas.width); self.assertLessEqual(y+h,atlas.height)
                    hashes.add(atlas.crop((x,y,x+w,y+h)).tobytes())
                if len(info['frames'])>1: self.assertGreater(len(hashes),1)

    def test_sizes_and_seeds(self):
        for k in st.WORLDS:
            for size in ((128,96),(384,164),(180,240)):
                with self.subTest(key=k,size=size):
                    def render():
                        img=st.canvas(size)
                        for layer in st.world(k,size,41,.375).values():
                            self.assertEqual(layer.size,size); img.alpha_composite(layer)
                        self.assertEqual(img.getchannel('A').getextrema(),(255,255)); return img.tobytes()
                    self.assertEqual(render(),render())

    def test_import(self):
        im=st.canvas((8,4)); im.putpixel((6,2),(20,30,40,255)); im.save(self.out/'src.png')
        self.assertEqual(st.swatches(self.out/'src.png'),[(20,30,40)])
        r={'name':'source','size':[4,4],'frames':2,'layers':[{'type':'png','file':'src.png','strip':2}],'palette':['#ff4466']}
        info=st.export(r,self.out,self.out); self.assertEqual(info['warnings'],['empty frame 0'])
        self.assertIn((255,68,102,255),[c for _,c in st.from_png(self.out/'source/sheet.png').getcolors()])

    def test_examples(self):
        src=ROOT/'templates/studio/showcase.json'
        for r in json.loads(src.read_text(encoding='utf8')):
            self.assertFalse(st.export(r,self.out,src.parent)['warnings'])

    def test_depth(self):
        r=st.preset('snow'); r['hide']=['flakes']; r['layers']=[dict(name='companion',type='sprite',key='fox',before='pines')]
        keys=list(dict(st.layers(r,0,self.out))); self.assertNotIn('flakes',keys)
        self.assertEqual(keys.index('companion')+1,keys.index('pines'))

    def test_guardrails(self):
        for value in ['../abc','bad/name','']:
            with self.assertRaises(ValueError): st.ident(value)
        with self.assertRaises(ValueError): st.canvas((0,0))
        with self.assertRaises(ValueError): st.artwork({'type':'grid','rows':['.','..']},(4,4),0,0,self.out)
        for effect in ['rain','leaves','snow','stars','fireflies']:
            self.assertEqual(st.particles(effect,(80,60),7,0,60).tobytes(),st.particles(effect,(80,60),7,1,60).tobytes())

if __name__=='__main__': unittest.main()
