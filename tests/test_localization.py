import unittest
import io, zipfile
from engine import PARTS, sample
from advisor import analyze
from breadboard import check_layout
from pcb_design import design, export_bundle

class PersianLocalizationTests(unittest.TestCase):
    def test_every_component_has_persian_name_and_pin_names(self):
        self.assertEqual(len(PARTS), 60)
        for key, meta in PARTS.items():
            with self.subTest(component=key):
                self.assertTrue(meta.get('name_fa'))
                self.assertTrue(any('\u0600' <= ch <= '\u06ff' for ch in meta['name_fa']))
                self.assertEqual(len(meta['pins_fa']), len(meta['pins']))
                self.assertEqual(len(meta['pins_short_fa']), len(meta['pins']))
                self.assertTrue(all(any('\u0600' <= ch <= '\u06ff' for ch in pin) for pin in meta['pins_fa']))

    def test_connection_explanation_uses_persian_component_names_and_pins(self):
        result = analyze(sample())
        text = result['relations'][0]['text']
        self.assertIn('مولد سیگنال متناوب VAC1', text)
        self.assertIn('مقاومت R1', text)
        self.assertIn('خروجی متناوب', text)
        self.assertIn('پایه ۱', text)

    def test_short_circuit_warning_names_battery_in_persian(self):
        project = sample()
        project['wires'].append({'a':'BAT1','pa':0,'b':'BAT1','pb':1})
        result = analyze(project)
        short = next(x for x in result['issues'] if x['code']=='short')
        self.assertIn('باتری BAT1', short['message'])

    def test_breadboard_warning_uses_persian_component_name(self):
        project = sample()
        project['breadboard'] = {'BAT1': {'col': 1, 'row': 1, 'rotation': 0}}
        result = check_layout(project)
        msg = next(x['message'] for x in result['issues'] if x['code']=='bounds')
        self.assertIn('باتری BAT1', msg)

    def test_pcb_export_contains_persian_bom(self):
        project = sample()
        d = design(project)
        bundle = zipfile.ZipFile(io.BytesIO(export_bundle(d, project)))
        self.assertIn('BOM_FA.csv', bundle.namelist())
        text = bundle.read('BOM_FA.csv').decode('utf-8-sig')
        self.assertIn('نام فارسی قطعه', text)
        self.assertIn('مقاومت', text)

    def test_pcb_drc_warning_uses_persian_component_name(self):
        project = sample()
        base = design(project, {'width_mm':160,'height_mm':120})
        placements = base['placements']
        placements['BAT1'] = {'x_mm': 1.0, 'y_mm': 1.0, 'rotation_deg': 0}
        result = design(project, {'width_mm':160,'height_mm':120,'placements':placements})
        # The deliberately invalid battery placement must produce a Persian DRC issue.
        self.assertTrue(result['issues'])
        self.assertTrue(any(any('\u0600' <= ch <= '\u06ff' for ch in issue['message']) for issue in result['issues']))

if __name__ == '__main__':
    unittest.main()
