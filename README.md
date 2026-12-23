# Equivalent mutant detection (non-LLM prototype)

Two detectors for Java mutants, evaluated on the Java part of MutantBench:

1. **TCE**: compile original and mutant with `javac -g:none` and compare the class files.
2. **Pattern rules**: rewrite the changed line to a standard form (identity elements, constant folding, `a + -b` to `a - b`, integer boundaries) and compare.

A mutant is labelled EQUIVALENT only when one detector gives strong evidence; otherwise NOT_DETECTED.

## Setup
- JDK 17+ (`javac`, `javap` on PATH), Python 3.9+
- `pip install -r requirements.txt`

## Run
```
bash scripts/tce_check.sh                 # 8-pair javac / javap check
bash tests/make_toy.sh                    # toy example
python src/run_all.py tests/toy/pairs.csv # run detectors -> results.csv
python src/evaluate.py                    # audit, confusion matrices, per-operator, false positives
```
For MutantBench, build `pairs.csv` (id, orig_path, mut_path, is_equivalent, operator) from the `.ttl` metadata, then run `python src/run_all.py pairs.csv 100` for a first subset.

## Sample data (made up, for testing the notebook)
`sample/` holds a small made-up `.ttl` and matching Java files that exercise many edge cases (label formats, link styles, compile failures, a String-swap false positive). `sample/EXPECTED_RESULTS.md` says what each entry should produce.
In the notebook set `TTL = 'sample/sample_mutantbench.ttl'` (cells 4a and 4b) and `BASE_DIR = 'sample/sample_data'` (cell 4c).

## Notebook
`notebooks/equiv_mutants_full.ipynb` runs everything in Google Colab (setup, javap check, toy run, `.ttl` loading, compile audit, evaluation, optional Soot/ProGuard, Git push).

## Optional: Soot / ProGuard
```
python scripts/optimize_compare.py --tool none        # baseline
python scripts/optimize_compare.py --tool soot --soot-jar tools/soot.jar
python scripts/optimize_compare.py --tool proguard --proguard-sh tools/proguard-x.y.z/bin/proguard.sh
```
Compiles 8 pairs, runs the optimizer on both sides and compares the class files. The Soot and ProGuard modes have not been tested.

## Data
MutantBench is **not** included. Download it from the dataset record and check its licence. Labels come from earlier studies and are not independently verified.

## Limits
- Rules assume integers; the `+` swap is wrong for String concatenation.
- javac optimizes very little, so TCE is expected to catch few mutants (see `scripts/tce_check.sh`).
- Results are on small programs, against reference labels.
