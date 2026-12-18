import pathlib, sys, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import engine
from soil_lab import experiment
class SoilDiscriminationTests(unittest.TestCase):
    def payload(self,material):
        return dict(project=engine.sample(),soil=dict(profile='forest',depth_cm=.7,height_cm=.2),material=material,diameter_cm=8,thickness_mm=1)
    def test_copper_is_in_ranked_candidates_without_fake_confidence(self):
        r=experiment(self.payload('copper'));d=r['discrimination'];self.assertIn('copper',[x['key'] for x in d['ranking']]);self.assertIsNone(d['confidence_pct']);self.assertIn('line1',r['device_display'])
    def test_plastic_does_not_leak_ground_truth(self):
        r=experiment(self.payload('plastic'));d=r['discrimination'];self.assertEqual(d['status'],'weak');self.assertIsNone(d['best_key']);self.assertEqual(r['baseline'],r['target'])
