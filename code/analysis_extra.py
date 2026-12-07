"""Extra analyses on the adjudicated labels (imports adjudicate.py's `final`). Writes results_extra.json (numbers only)
and private/glossary_broken_entries.json (dictionary strings + IDs, no caption text).
- pairwise exact McNemar on meaning lost (lenient), Holm-adjusted within the family of system comparisons
- per-judge meaning-lost counts on the final figurative population (Haiku only, Gemini only, adjudicated)
- per-batch judge agreement (raw, positive, kappa, AC1) for every batch
- cross-batch consistency: identical strings for the same item judged in different batches -> same final label?
- glossary: base errors and repairs, judge-free verbatim insertion count, breakage by target type, broken en->zh entries
"""
import contextlib, importlib.util, io, json, os, re
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(HERE, 'private', *a)
rd = lambda p: [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
spec = importlib.util.spec_from_file_location('adj', os.path.join(HERE, 'adjudicate.py')); A = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(A)
final, mcnemar, wilson = A.final, A.mcnemar, A.wilson
items = {d['item_id']: d for d in rd(P('items_full.jsonl'))}
fig = [(i, f) for i, f in final.items() if f['use'] == 'figurative']
res = {'n_figurative': len(fig)}


def agree(a, b):
    n = len(a)
    if not n:
        return {}
    both = sum(x and y for x, y in zip(a, b)); neither = sum((not x) and (not y) for x, y in zip(a, b)); disc = n - both - neither
    po = (both + neither) / n; pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb); pi = (pa + pb) / 2; pg = 2 * pi * (1 - pi)
    return {'n': n, 'raw': round(po, 3), 'pos_agree': round(2 * both / (2 * both + disc), 3) if 2 * both + disc else None,
            'kappa': round((po - pe) / (1 - pe), 3) if pe < 1 else None, 'AC1': round((po - pg) / (1 - pg), 3) if pg < 1 else None}


# ---- batches: (tag, input, key, haiku, gemini)
B = [('1', 'judge_input.jsonl', 'judge_key.json', 'judge_haiku.jsonl', 'judge_gemini.jsonl'),
     ('new', 'judge_input_new.jsonl', 'judge_key_new.json', 'judge_haiku_new.jsonl', 'judge_gemini_new.jsonl'),
     ('line', 'judge_input_line.jsonl', 'judge_key_line.json', 'judge_haiku_line.jsonl', 'judge_gemini_line.jsonl')]
per_judge = {}
strings = {}   # (item, text) -> list of (batch, system)
res['agreement_by_batch'] = {}
for tag, fi, fk, fh, fg in B:
    if not os.path.exists(P(fg)):
        continue
    key = json.load(open(P(fk), encoding='utf-8'))
    inp = {r['item_id']: r for r in rd(P(fi))}
    H = {r['item_id']: r for r in rd(P(fh))}
    if tag == '1':
        for r in rd(P('judge_haiku_rejudge.jsonl')):
            H[r['item_id']]['labels'] = r['labels']
    G = {r['item_id']: r for r in rd(P(fg))}
    La, Lb, Ma, Mb = [], [], [], []
    for iid, r in inp.items():
        for lab, txt in r['translations'].items():
            s = key[iid][lab]
            strings.setdefault((iid, txt), []).append((tag, s))
            h, g = H[iid]['labels'][lab], G[iid]['labels'][lab]
            La.append(h['L']); Lb.append(g['L']); Ma.append(h['M']); Mb.append(g['M'])
            if iid in final and final[iid]['use'] == 'figurative':
                for jn, J in (('haiku', h), ('gemini', g)):
                    per_judge.setdefault(s, Counter())[jn] += 1 - J['M']
    res['agreement_by_batch'][tag] = {'L': agree(La, Lb), 'M': agree(Ma, Mb),
                                      'use_same': sum(H[i]['use'] == G[i]['use'] for i in inp)}
res['meaning_lost_by_judge'] = {s: {**dict(c), 'adjudicated': sum(1 - f['labels'][s]['Ml'] for _, f in fig if s in f['labels'])}
                                for s, c in sorted(per_judge.items())}

# ---- cross-batch consistency of final labels for identical strings
cons = Counter()
for (iid, txt), lst in strings.items():
    bts = {b for b, _ in lst}
    if len(bts) > 1 and iid in final:
        labs = {(final[iid]['labels'][s]['L'], final[iid]['labels'][s]['Ml']) for _, s in lst if s in final[iid]['labels']}
        cons['pairs'] += 1; cons['same_final_label'] += len(labs) == 1
res['cross_batch_identical_strings'] = dict(cons)

# ---- pairwise system comparisons, Holm-adjusted
systems = sorted({s for _, f in fig for s in f['labels']})
ref = 'deepl_classic_line' if 'deepl_classic_line' in systems else 'deepl_classic'
fam = [(ref, s) for s in ('google_nmt', 'hy-mt2-7b', 'plamo-8b', 'plamo-2b-b12987') if s in systems] + [('plamo-8b', 'plamo-2b-b12987')]
if ref != 'deepl_classic':
    fam += [('deepl_classic', ref)]
rows = []
for a, b in fam:
    x = sum(f['labels'][a]['Ml'] == 1 and f['labels'][b]['Ml'] == 0 for _, f in fig)
    y = sum(f['labels'][a]['Ml'] == 0 and f['labels'][b]['Ml'] == 1 for _, f in fig)
    rows.append({'a': a, 'b': b, 'only_b_lost': x, 'only_a_lost': y, 'p': mcnemar(x, y)})
order = sorted(range(len(rows)), key=lambda i: rows[i]['p']); m = len(rows); run = 0
for rank, i in enumerate(order):
    run = max(run, min(1.0, (m - rank) * rows[i]['p'])); rows[i]['p_holm'] = round(run, 4)
res['pairwise_meaning_lost'] = {'reference': ref, 'rows': rows}

# ---- glossary
GL = json.load(open(os.path.join(HERE, 'glossary_entries.json'), encoding='utf-8'))
outs = {(o['item_id'], o['system']): o['text'] for o in rd(P('outputs_deepl.jsonl'))}


def entry(iid):
    it = items[iid]; d = GL.get(f"{it['src_lang']}-{it['tgt_lang']}", {}); line = it['target']
    norm = line.lower() if it['src_lang'] == 'en' else re.sub(r'\s+', '', line) if it['src_lang'] in ('zh', 'ja') else line
    h = [(k, v) for k, v in d.items() if (k.lower() in norm if it['src_lang'] == 'en' else k in norm or k in line)]
    if h:
        return max(h, key=lambda kv: len(kv[0]))
    k = it['idiom'].lower() if it['src_lang'] == 'en' else it['idiom']
    return (k, d[k]) if k in d else None


deflike = lambda t: bool(re.match(r'to ', t) or len(t.split()) >= 4 or re.search(r"\b(one's|oneself|something|someone)\b", t))
g = {'entries': 0, 'verbatim_gloss': 0, 'verbatim_base': 0}
for iid in items:
    e = entry(iid)
    if e:
        g['entries'] += 1; t = e[1].lower()
        g['verbatim_gloss'] += t in outs[(iid, 'deepl_classic_gloss')].lower(); g['verbatim_base'] += t in outs[(iid, 'deepl_classic')].lower()
base, gl = 'deepl_classic', 'deepl_classic_gloss'
g['fig_base_lost'] = sum(1 - f['labels'][base]['Ml'] for _, f in fig)
g['fig_base_lost_repaired'] = sum(f['labels'][base]['Ml'] == 0 and f['labels'][gl]['Ml'] == 1 for _, f in fig)
typ = Counter(); broken_zh = []
for iid, f in fig:
    e = entry(iid); it = items[iid]
    t = 'none' if not e else ('en_target_definition' if it['tgt_lang'] == 'en' and deflike(e[1]) else 'en_target_short' if it['tgt_lang'] == 'en' else 'zh_target')
    a, b = f['labels'][base], f['labels'][gl]
    typ[(t, 'n')] += 1; typ[(t, 'broken_lenient')] += a['Ml'] == 1 and b['Ml'] == 0
    typ[(t, 'broken_strict')] += a['Ms'] == 1 and b['Ms'] == 0; typ[(t, 'repaired')] += a['Ml'] == 0 and b['Ml'] == 1
    if t == 'zh_target' and a['Ml'] == 1 and b['Ml'] == 0:
        broken_zh.append({'item_id': iid, 'idiom': it['idiom'], 'glossary_target': e[1], 'gloss_en': it['gloss_en'][:160]})
g['by_target_type'] = {f'{k[0]}:{k[1]}': v for k, v in sorted(typ.items())}
# entry audit: deterministic flags ([..] domain tags, '...' placeholders) + wrong-sense entries noted by reading the 7 broken
# en->zh entries against the English meaning (recorded in private/glossary_entry_audit.json)
AUTHOR_WRONG_SENSE = {'nowhere near', 'comfort zone', 'let alone'}
audit = []
for iid in items:
    e = entry(iid)
    if not e:
        continue
    flags = []
    if re.search(r'\[[^\]]+\]', e[1]): flags.append('domain_tag')
    if '...' in e[1] or '…' in e[1]: flags.append('placeholder')
    if items[iid]['idiom'] in AUTHOR_WRONG_SENSE: flags.append('wrong_sense_noted')
    if flags:
        audit.append({'item_id': iid, 'idiom': items[iid]['idiom'], 'target': e[1], 'flags': flags})
json.dump(audit, open(P('glossary_entry_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
bad_det = {a['item_id'] for a in audit if {'domain_tag', 'placeholder'} & set(a['flags'])}
bad_all = {a['item_id'] for a in audit}
for name, excl in (('excl_deterministic_flags', bad_det), ('excl_all_flagged', bad_all)):
    rep = sum(f['labels'][base]['Ml'] == 0 and f['labels'][gl]['Ml'] == 1 for i, f in fig if i not in excl)
    brk = sum(f['labels'][base]['Ml'] == 1 and f['labels'][gl]['Ml'] == 0 for i, f in fig if i not in excl)
    g['sensitivity_' + name] = {'excluded': len(excl), 'repaired': rep, 'broken': brk, 'p': mcnemar(brk, rep)}
g['fig_without_entry'] = sum(1 for i, _ in fig if not entry(i))
res['glossary_classic'] = g
json.dump(broken_zh, open(P('glossary_broken_entries.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(res, open(os.path.join(HERE, 'results_extra.json'), 'w'), indent=1)
print(json.dumps(res, indent=1))
