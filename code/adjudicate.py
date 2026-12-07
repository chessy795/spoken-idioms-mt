"""Final labels = Haiku and Gemini where they agree, Opus 5.5 adjudication where they disagree.
Use (figurative/literal/not_idiom): agreed use, else Opus's use for that item (if any case of it was adjudicated), else dropped.
Meaning from Opus: kept / kept_but_broken_insertion / lost. M_strict counts broken insertion as lost; M_lenient as kept.
Writes results_final.json (numbers only).
"""
import json, math, os, re
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(HERE, 'private', *a)
rd = lambda p: [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
key = json.load(open(P('judge_key.json'), encoding='utf-8'))
inp = {r['item_id']: r for r in rd(P('judge_input.jsonl'))}
H = {r['item_id']: r for r in rd(P('judge_haiku.jsonl'))}
for r in rd(P('judge_haiku_rejudge.jsonl')):
    H[r['item_id']]['labels'] = r['labels']
G = {r['item_id']: r for r in rd(P('judge_gemini.jsonl'))}
akey = json.load(open(P('adjudicate_key.json'), encoding='utf-8'))
O = {r['case_id']: r for r in rd(P('judge_opus_adjudicate.jsonl'))}
case_in = {r['case_id']: r for r in rd(P('adjudicate_input.jsonl'))}

# Opus verdict per (item, translation string)
ov, ouse = {}, defaultdict(list)
for cid, k in akey.items():
    o = O[cid]
    ov[(k['item_id'], case_in[cid]['translation'])] = o
    ouse[k['item_id']].append(o['use'])


def wilson(k, n, z=1.96):
    if not n:
        return [None, None]
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 3), round(min(1, c + h), 3)]


def mcnemar(b, c):
    n = b + c
    return 1.0 if not n else round(min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n), 4)


res = {}
# control check: Opus vs the agreed label on the 40 agreed cases
ag = [(cid, k) for cid, k in akey.items() if not k['disagreement']]
okL = sum(O[c]['L'] == H[k['item_id']]['labels'][k['label']]['L'] for c, k in ag)
okM = sum((O[c]['meaning'] != 'lost') == bool(H[k['item_id']]['labels'][k['label']]['M']) for c, k in ag)
res['opus_on_agreed_cases'] = {'n': len(ag), 'L_same': okL, 'M_same_lenient': okM}
# who Opus sided with on disagreements
side = Counter()
for cid, k in akey.items():
    if not k['disagreement']:
        continue
    h, g = H[k['item_id']]['labels'][k['label']], G[k['item_id']]['labels'][k['label']]
    om = int(O[cid]['meaning'] != 'lost')
    if h['M'] != g['M']:
        side['M_haiku' if om == h['M'] else 'M_gemini'] += 1
    if h['L'] != g['L']:
        side['L_haiku' if O[cid]['L'] == h['L'] else 'L_gemini'] += 1
    side['meaning_' + O[cid]['meaning']] += 1
res['opus_sided_with'] = dict(side)

final = {}
for iid, r in inp.items():
    u = H[iid]['use'] if H[iid]['use'] == G[iid]['use'] else (Counter(ouse[iid]).most_common(1)[0][0] if ouse[iid] else None)
    if not u:
        continue
    labs = {}
    for lab, txt in r['translations'].items():
        h, g = H[iid]['labels'][lab], G[iid]['labels'][lab]
        o = ov.get((iid, txt))
        if (h['L'], h['M']) == (g['L'], g['M']) and not (o and h != g):
            labs[key[iid][lab]] = {'L': h['L'], 'Ms': h['M'], 'Ml': h['M']}
        elif o:
            labs[key[iid][lab]] = {'L': o['L'], 'Ms': int(o['meaning'] == 'kept'), 'Ml': int(o['meaning'] != 'lost')}
    opaque = (not H[iid]['transparent']) and (not G[iid]['transparent'])
    final[iid] = {'use': u, 'opaque_both': opaque, 'opaque_either': (not H[iid]['transparent']) or (not G[iid]['transparent']), 'labels': labs}
res['final_use'] = dict(Counter(f['use'] for f in final.values()))

# second batch: Google NMT + local mt_bench2 models, judged separately (own blinded key); use/opaque stay from batch 1
for TAG in ('new', 'line'):
    if not os.path.exists(P(f'judge_opus_adjudicate_{TAG}.jsonl')):
        continue
    key2 = json.load(open(P(f'judge_key_{TAG}.json'), encoding='utf-8'))
    inp2 = {r['item_id']: r for r in rd(P(f'judge_input_{TAG}.jsonl'))}
    H2 = {r['item_id']: r for r in rd(P(f'judge_haiku_{TAG}.jsonl'))}
    G2 = {r['item_id']: r for r in rd(P(f'judge_gemini_{TAG}.jsonl'))}
    ak2 = json.load(open(P(f'adjudicate_key_{TAG}.json'), encoding='utf-8'))
    O2 = {r['case_id']: r for r in rd(P(f'judge_opus_adjudicate_{TAG}.jsonl'))}
    ci2 = {r['case_id']: r for r in rd(P(f'adjudicate_input_{TAG}.jsonl'))}
    ov2 = {(k['item_id'], ci2[c]['translation']): O2[c] for c, k in ak2.items()}
    ag2 = [(c, k) for c, k in ak2.items() if not k['disagreement']]
    res[f'opus_on_agreed_cases_{TAG}'] = {'n': len(ag2), 'L_same': sum(O2[c]['L'] == H2[k['item_id']]['labels'][k['label']]['L'] for c, k in ag2),
                                       'M_same_lenient': sum((O2[c]['meaning'] != 'lost') == bool(H2[k['item_id']]['labels'][k['label']]['M']) for c, k in ag2)}
    res[f'{TAG}_batch_disagreements'] = sum(k['disagreement'] for k in ak2.values())
    for iid, f in final.items():
        for lab, txt in inp2[iid]['translations'].items():
            h, g = H2[iid]['labels'][lab], G2[iid]['labels'][lab]
            o = ov2.get((iid, txt))
            if (h['L'], h['M']) == (g['L'], g['M']):
                f['labels'][key2[iid][lab]] = {'L': h['L'], 'Ms': h['M'], 'Ml': h['M']}
            elif o:
                f['labels'][key2[iid][lab]] = {'L': o['L'], 'Ms': int(o['meaning'] == 'kept'), 'Ml': int(o['meaning'] != 'lost')}
    key = {i: {**key[i], **{(TAG + l): s for l, s in key2[i].items()}} for i in key}

systems = sorted({s for i in key for s in key[i].values()})
rows = []
for s in systems:
    fig = [f for f in final.values() if f['use'] == 'figurative' and s in f['labels']]
    for pop, sel in (('all_fig', fig), ('opaque_both', [f for f in fig if f['opaque_both']]), ('opaque_either', [f for f in fig if f['opaque_either']])):
        n = len(sel)
        lte = sum(f['labels'][s]['L'] and not f['labels'][s]['Ml'] for f in sel)
        ls = sum(not f['labels'][s]['Ms'] for f in sel); ll = sum(not f['labels'][s]['Ml'] for f in sel)
        rows.append({'system': s, 'pop': pop, 'n': n, 'LTE': lte, 'LTE_wilson': wilson(lte, n),
                     'lost_lenient': ll, 'lost_lenient_wilson': wilson(ll, n), 'lost_strict': ls, 'lost_strict_wilson': wilson(ls, n)})
res['rows'] = rows

for base, gl in (('deepl_classic', 'deepl_classic_gloss'), ('deepl_nextgen', 'deepl_nextgen_gloss')):
    st = Counter()
    for f in final.values():
        if base not in f['labels'] or gl not in f['labels']:
            continue
        a, b = f['labels'][base], f['labels'][gl]
        grp = 'fig' if f['use'] == 'figurative' else 'ctrl_' + f['use']
        st[grp + '_n'] += 1
        for m in ('Ml', 'Ms'):
            st[f'{grp}_{m}_repaired'] += a[m] == 0 and b[m] == 1
            st[f'{grp}_{m}_broken'] += a[m] == 1 and b[m] == 0
        st[grp + '_L_up'] += a['L'] == 0 and b['L'] == 1; st[grp + '_L_down'] += a['L'] == 1 and b['L'] == 0
    st = dict(st)
    for grp in ('fig', 'ctrl_literal', 'ctrl_not_idiom'):
        for m in ('Ml', 'Ms'):
            st[f'{grp}_{m}_mcnemar_p'] = mcnemar(st.get(f'{grp}_{m}_repaired', 0), st.get(f'{grp}_{m}_broken', 0))
    res['glossary_' + base] = st

json.dump(res, open(os.path.join(HERE, 'results_final.json'), 'w'), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))
for r in rows:
    print(r['system'], r['pop'], 'n', r['n'], 'LTE', r['LTE'], r['LTE_wilson'], 'lost len', r['lost_lenient'], r['lost_lenient_wilson'], 'strict', r['lost_strict'], r['lost_strict_wilson'])
