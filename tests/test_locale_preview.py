import unittest,json,re
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[1]
class TextParser(HTMLParser):
    def __init__(self): super().__init__(); self.data=[]
    def handle_data(self,data):
        if re.search(r'[\u0600-\u06ff]',data): self.data.append(data.strip())
class TestLocalePreview(unittest.TestCase):
    def setUp(self): self.d=json.loads((ROOT/'app/locale-en.json').read_text(encoding='utf-8'))
    def test_dictionary_sync(self):
        js=(ROOT/'app/locale-en.js').read_text(encoding='utf-8'); self.assertEqual(json.loads(js.removeprefix('window.MetalEnglish = ').rstrip().removesuffix(';')),self.d)
    def test_static_ui_coverage(self):
        p=TextParser();p.feed((ROOT/'app/index.html').read_text(encoding='utf-8')); self.assertEqual([], [s for s in p.data if s not in self.d])
    def test_display_metadata_coverage(self):
        from engine import PARTS
        for part in PARTS.values(): self.assertIn(part['name_fa'],self.d)
    def test_locale_link_and_notice(self):
        s=(ROOT/'app/language.js').read_text(encoding='utf-8');self.assertIn("switcher.target='_blank'",s);self.assertIn('English interface preview',s)
if __name__=='__main__': unittest.main()
