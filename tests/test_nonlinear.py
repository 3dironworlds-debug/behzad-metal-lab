import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import PARTS, simulate
from advisor import analyze
from dc_solver import sample_bjt, dc_operating_point, spice_netlist


def project(parts, wires):
    return dict(name='test', parts=parts, wires=wires, frequency=100000,
                target=dict(material='plastic', diameter=8, distance=15, offset=0, tilt=0))


class NonlinearTests(unittest.TestCase):
    def test_bjt_demo_operating_point(self):
        p = sample_bjt()
        r = dc_operating_point(p)
        q = r['devices']['Q1']
        self.assertTrue(r['converged'])
        self.assertGreater(q['vBE'], .55)
        self.assertGreater(q['iC_mA'], 1.0)
        self.assertTrue(r['leds']['LED1']['on'])
        self.assertAlmostEqual(r['leds']['LED1']['current_mA'], q['iC_mA'], places=2)

    def test_npn_demo_has_no_advisor_block(self):
        self.assertFalse(analyze(sample_bjt())['blocked'])

    def test_diode_forward_bias(self):
        p = project([
            dict(id='V', type='battery', value=5, x=0, y=0, px=0, pz=0),
            dict(id='R', type='resistor', value=1000, x=0, y=0, px=0, pz=0),
            dict(id='D', type='diode', value=.7, x=0, y=0, px=0, pz=0),
        ], [dict(a='V',pa=0,b='R',pb=0), dict(a='R',pa=1,b='D',pb=0), dict(a='D',pa=1,b='V',pb=1)])
        d = dc_operating_point(p)['diodes']['D']
        self.assertTrue(d['on'])
        self.assertGreater(d['current_mA'], 1)
        self.assertLess(d['voltage'], 1.0)

    def test_zener_reverse_breakdown(self):
        p = project([
            dict(id='V', type='battery', value=9, x=0, y=0, px=0, pz=0),
            dict(id='R', type='resistor', value=1000, x=0, y=0, px=0, pz=0),
            dict(id='ZD', type='zener', value=3.9, x=0, y=0, px=0, pz=0),
        ], [dict(a='V',pa=0,b='R',pb=0), dict(a='R',pa=1,b='ZD',pb=1), dict(a='ZD',pa=0,b='V',pb=1)])
        d = dc_operating_point(p)['diodes']['ZD']
        self.assertTrue(d['reverse_breakdown'])
        self.assertAlmostEqual(abs(d['voltage']), 3.9, delta=.15)

    def test_pnp_active_region(self):
        p = project([
            dict(id='V', type='battery', value=9, x=0, y=0, px=0, pz=0),
            dict(id='RB', type='resistor', value=220000, x=0, y=0, px=0, pz=0),
            dict(id='RC', type='resistor', value=1000, x=0, y=0, px=0, pz=0),
            dict(id='Q', type='pnp', value=100, x=0, y=0, px=0, pz=0),
        ], [dict(a='V',pa=0,b='Q',pb=2), dict(a='V',pa=1,b='RB',pb=0),
            dict(a='RB',pa=1,b='Q',pb=0), dict(a='Q',pa=1,b='RC',pb=0),
            dict(a='RC',pa=1,b='V',pb=1)])
        q = dc_operating_point(p)['devices']['Q']
        self.assertEqual(q['region'], 'فعال')
        self.assertGreater(q['iC_mA'], 1)

    def test_spice_netlist_contains_semiconductor_models(self):
        text = spice_netlist(sample_bjt())
        self.assertIn('QBC547B_EDU', text)
        self.assertIn('.model QBC547B_EDU NPN', text)
        self.assertIn('.op', text)

    def test_ac_solver_does_not_silently_ignore_bjt(self):
        with self.assertRaises(ValueError):
            simulate(sample_bjt())


    def test_base_resistor_warning(self):
        p = sample_bjt()
        p['parts'] = [x for x in p['parts'] if x['id'] != 'RB1']
        p['wires'] = [w for w in p['wires'] if 'RB1' not in (w['a'], w['b'])]
        p['wires'].append(dict(a='BAT1', pa=0, b='Q1', pb=0))
        codes = {item['code'] for item in analyze(p)['issues']}
        self.assertIn('base_resistor', codes)

    def test_bjt_cutoff_when_base_unconnected(self):
        p = sample_bjt()
        p['wires'] = [w for w in p['wires'] if not (w['a'] == 'RB1' and w['b'] == 'Q1')]
        q = dc_operating_point(p)['devices']['Q1']
        self.assertEqual(q['region'], 'قطع')
        self.assertLess(q['iC_mA'], .001)

    def test_dc_direct_supply_short_is_rejected(self):
        p = sample_bjt()
        p['wires'].append(dict(a='BAT1', pa=0, b='BAT1', pb=1))
        with self.assertRaises(ValueError):
            dc_operating_point(p)

    def test_library_modes(self):
        for kind in ('diode', 'zener', 'schottky', 'bjt', 'pnp'):
            self.assertTrue(PARTS[kind]['supported'])
            self.assertIn('dc-op', PARTS[kind]['modes'])
            self.assertNotIn('ac', PARTS[kind]['modes'])


if __name__ == '__main__':
    unittest.main()
