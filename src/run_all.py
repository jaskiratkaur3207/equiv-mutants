"""Run both detectors on every pair in pairs.csv and write results.csv.
Usage: python src/run_all.py pairs.csv [limit]
pairs.csv columns: id, orig_path, mut_path, is_equivalent, operator
"""
import pathlib, sys
import pandas as pd
from detectors import tce, rules, categorize

pairs = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else 'pairs.csv')
if len(sys.argv) > 2:
    pairs = pairs.head(int(sys.argv[2]))          # run a small subset first

rows = []
for i, (_, r) in enumerate(pairs.iterrows(), 1):
    o, m = pathlib.Path(r.orig_path), pathlib.Path(r.mut_path)
    base = dict(id=r.id, operator=r.operator, truth=int(r.is_equivalent))
    if not (o.exists() and m.exists()):
        rows.append(dict(base, tce='MISSING', tce_reason='file not found', tce_error='', rules='MISSING', final='MISSING'))
        continue
    ot, mt = o.read_text(errors='ignore'), m.read_text(errors='ignore')
    t, err = tce(o, m)
    ru = rules(ot, mt)
    final = 'EQUIVALENT' if (t == 'EQUIVALENT' or ru == 'EQUIVALENT') else 'NOT_DETECTED'
    rows.append(dict(base, tce=t, tce_reason=categorize(err), tce_error=err, rules=ru, final=final))
    print(i, r.id, t, ru, final)

pd.DataFrame(rows).to_csv('results.csv', index=False)
print('saved results.csv with', len(rows), 'rows')
