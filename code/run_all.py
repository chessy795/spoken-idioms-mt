"""One entry point that rebuilds every number from the saved outputs and labels (no API or model calls):
score_det.py -> aggregate.py (single-judge stats, results.json) -> adjudicate.py (results_final.json) -> analysis_extra.py (results_extra.json).
Item building, translation and judging are separate steps: build_pilot.py, translate_*.py, judge_prep.py, batch_prep.py.
Run: python -I -X utf8 run_all.py
"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for s in ('score_det.py', 'aggregate.py', 'adjudicate.py', 'analysis_extra.py'):
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', os.path.join(HERE, s)], capture_output=True, text=True, encoding='utf-8')
    print(s, 'ok' if r.returncode == 0 else 'FAILED\n' + r.stderr[-2000:])
    if r.returncode:
        sys.exit(1)
