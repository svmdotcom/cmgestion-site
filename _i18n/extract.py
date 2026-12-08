import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from core import *
allsegs = {}
for p in pages():
    soup = BeautifulSoup(open(os.path.join(ROOT, p), encoding='utf-8').read(), 'html.parser')
    for s in segments_of(soup): allsegs.setdefault(s, set()).add(p)
js = open(os.path.join(ROOT, 'assets/croquis.js'), encoding='utf-8').read()
for s in croquis_segments(js): allsegs.setdefault(s, set()).add('assets/croquis.js')
json.dump({k: sorted(v) for k, v in allsegs.items()}, open(os.path.join(ROOT, '_i18n/fr_segments.json'), 'w'), ensure_ascii=False, indent=1)
print(len(allsegs), 'segments', sum(len(k.split()) for k in allsegs), 'mots')
