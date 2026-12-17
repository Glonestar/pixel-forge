import unittest,tempfile,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'forge'))
import studio as st, pf_project as project
from PIL import Image
from types import SimpleNamespace

class ProjectTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.out=Path(tmp.name)
        self.src=ROOT/'templates/projects'; self.style=project.load(self.src/'grove.json')

    def test_boundaries(self):
        for k in ['ranger','forest','fox']:
            with self.assertRaises(ValueError): project.resolve(st.preset(k),self.style)
        for kind in ['nine','architecture','rig']:
            with self.assertRaises(ValueError): project.resolve({'layers':[{'type':kind}]},self.style)
        self.style['allow_presets']=['sprite:fox']; project.resolve(st.preset('fox'),self.style)

    def test_same_brief(self):
        r=json.loads(project.read(self.src/'beacon.json')); snapshots=[]
        for k in ['grove','relay','harbour']:
            s=project.load(self.src/(k+'.json')); s['avoid_shapes']=snapshots
            st.export(project.resolve(r,s),self.out/k,self.src,s)
            folder=self.out/k/'beacon'; snapshots.append(str(folder/'first.png'))
            qa=json.loads(project.read(folder/'quality.json')); self.assertFalse(qa['alerts'],qa)
            self.assertEqual(len(qa['shape_matches']),len(snapshots)-1)
        s['avoid_shapes']=[snapshots[-1]]
        st.export(project.resolve(r,s),self.out,self.src,s)
        self.assertIn('silhouette near first.png',json.loads(project.read(self.out/'beacon/quality.json'))['alerts'])

    def test_auto_local(self):
        path=self.out/'custom.json';path.write_text(project.read(self.src/'beacon.json'),encoding='utf8')
        (self.out/'pixel-forge.style.json').write_text(project.read(self.src/'relay.json'),encoding='utf8')
        st.run(SimpleNamespace(studio=str(path),out=self.out,seed=None,frames=None,size=None,palette_from=None))
        self.assertTrue((self.out/'relay/beacon/first.png').exists())

    def test_editor(self):
        layer={'type':'grid','frames_rows':[['A.'],['.A']],'colors':{'A':'#112233ee'}}
        for x in [0,1]:self.assertEqual(st.artwork(layer,(2,1),0,x/2,self.out).getpixel((x,0)),(17,34,51,238))

if __name__=='__main__': unittest.main()
