"""Compile audit, confusion matrices (precision first), per-operator table, false positives.
Usage: python src/evaluate.py [results.csv]
"""
import sys
import pandas as pd

df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else 'results.csv')

# ---- 1. Compile audit ----
print('=== COMPILE AUDIT ===')
print('total pairs:', len(df))
print(df.tce.value_counts().to_string())
print('\nwhy pairs failed:')
failed = df[df.tce.isin(['ERROR', 'MISSING'])]
print(failed.tce_reason.value_counts().to_string() if len(failed) else 'none')

# ---- 2. Metrics on pairs that could be processed ----
d = df[df.final != 'MISSING'].reset_index(drop=True)

def counts(pred, truth):
    tp = int(((pred == 1) & (truth == 1)).sum()); fp = int(((pred == 1) & (truth == 0)).sum())
    fn = int(((pred == 0) & (truth == 1)).sum()); tn = int(((pred == 0) & (truth == 0)).sum())
    prec = round(tp / (tp + fp), 3) if tp + fp else 'no positive predictions'
    rec = round(tp / (tp + fn), 3) if tp + fn else 'no equivalent mutants'
    return dict(precision=prec, recall=rec, tp=tp, fp=fp, fn=fn, tn=tn)

detectors = {
    'TCE only': (d.tce == 'EQUIVALENT'),
    'Rules only': (d.rules == 'EQUIVALENT'),
    'Combined': (d.final == 'EQUIVALENT'),
}
print('\n=== PRECISION AND RECALL (positive class = equivalent) ===')
print(pd.DataFrame([dict(detector=n, **counts(p.astype(int), d.truth)) for n, p in detectors.items()]).to_string(index=False))

print('\n=== CONFUSION MATRICES ===')
for n, p in detectors.items():
    c = counts(p.astype(int), d.truth)
    print(f'\n{n}')
    print(pd.DataFrame({'truth equivalent': [c['tp'], c['fn']], 'truth not equivalent': [c['fp'], c['tn']]},
                       index=['predicted equivalent', 'predicted not detected']).to_string())

# ---- 3. Per operator ----
print('\n=== PER OPERATOR (Combined) ===')
comb = (d.final == 'EQUIVALENT').astype(int)
print(pd.DataFrame([dict(operator=op, n=len(g), **counts(comb[g.index], g.truth)) for op, g in d.groupby('operator')]).to_string(index=False))

# ---- 4. False positives (the costly errors) ----
fp = d[(d.final == 'EQUIVALENT') & (d.truth == 0)]
fp.to_csv('false_positives.csv', index=False)
print('\nfalse positives:', len(fp), '(saved to false_positives.csv)')
