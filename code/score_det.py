"""Deterministic (model-free) checks on every system output.
L_det: LitTER-style literalness. The output contains the idiom's image words (component senses that are NOT in the
       dictionary meaning). English target: stem match on image_en. Chinese target: any CEDICT equivalent in image_zh.
       L_det = 1 when hits >= min(2, number of image words).
M_det: meaning overlap, English targets only: share of content words of the short dictionary meaning found in the output.
Writes scores_det.csv (IDs and numbers only, public-safe).
"""
import csv, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
from build_pilot_words import words, stem   # noqa: E402

items = {d['item_id']: d for d in map(json.loads, open(os.path.join(HERE, 'private', 'items_full.jsonl'), encoding='utf-8'))}
outs = []
for fn in ('outputs_deepl.jsonl', 'outputs_haiku.jsonl', 'outputs_qwen.jsonl', 'outputs_deepseek.jsonl'):
    p = os.path.join(HERE, 'private', fn)
    if os.path.exists(p):
        outs += [json.loads(l) for l in open(p, encoding='utf-8')]

rows = []
for o in outs:
    it = items[o['item_id']]
    if not o.get('ok'):
        continue
    t = o['text']
    if it['tgt_lang'] == 'en':
        ow = words(t)
        img = set(it['image_en'])
        hits = len(img & ow)
        mean = words(re.split(r'[;/]', re.sub(r'\([^)]*\)', '', it['gloss_en']))[0])
        m = len(mean & ow) / len(mean) if mean else ''
    else:
        img = set(it['image_zh'])
        hits = sum(1 for z in img if z in t)
        m = ''
    rows.append(dict(item_id=o['item_id'], system=o['system'], n_image=len(img), image_hits=hits,
                     L_det=int(img != set() and hits >= min(2, len(img))), M_det=m if m == '' else round(m, 3)))
with open(os.path.join(HERE, 'scores_det.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print('rows', len(rows))
