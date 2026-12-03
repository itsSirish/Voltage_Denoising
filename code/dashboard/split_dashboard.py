"""Split a self-contained dashboard into smaller self-contained dashboards, one per experiment.
Each part keeps the raw movie (first method) plus the listed method ids; every per-method video and trace
lives inside its method entry, so nothing else in the page changes.
Usage: split_dashboard.py in.html out_dir 'name:id,id,...;name:id,...'"""
import json, re, sys
from pathlib import Path
src, out, spec = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
html = src.read_text(encoding='utf-8')
m = re.search(r'(<script id="payload" type="application/json">)(.*?)(</script>)', html, re.S)
pl = json.loads(m[2]); meths = {x['id']: x for x in pl['methods']}; raw = pl['methods'][0]
print('methods in file:', list(meths))
for part in spec.split(';'):
    name, ids = part.split(':'); ids = ids.split(',')
    miss = [i for i in ids if i not in meths]
    if miss: sys.exit(f'{name}: unknown method ids {miss}')
    p = dict(pl); p['methods'] = [raw] + [meths[i] for i in ids]
    page = html[:m.start(2)] + json.dumps(p, separators=(',', ':')) + html[m.end(2):]
    f = out / f'{name}.html'; f.write_text(page, encoding='utf-8')
    print(f'wrote {f.name}: {len(page) / 1e6:.0f} MB, raw + {ids}')
