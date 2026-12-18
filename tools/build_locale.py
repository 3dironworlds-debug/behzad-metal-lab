"""Regenerate the browser dictionary from the editable UTF-8 JSON source."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]/'app'
data=json.loads((root/'locale-en.json').read_text(encoding='utf-8'))
(root/'locale-en.js').write_text('window.MetalEnglish = '+json.dumps(data,ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
