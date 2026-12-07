"""Aggregate judge labels + deterministic checks into pilot numbers (results.json, results_table.csv). IDs and numbers only.

Populations
- Main: items a judge labels use == 'figurative'. One item per idiom, so item rates = idiom macro-averages.
- Lead metric: LTE_opaque (literal AND meaning lost) on figurative items the judge calls NOT transparent; on transparent
  idioms a literal rendering is usually also correct, so plain LTE is diluted.
- Controls: use == 'literal' or 'not_idiom'. Used to test glossary over-triggering.
Statistics
- Wilson 95% intervals for every rate (exact-ish at small counts); percentile bootstrap over items kept for LTE/lost.
- Glossary effect: paired, exact two-sided McNemar on discordant items (repaired vs broken), restricted to items that
  HAVE a glossary entry; broken cases split by a deterministic "fired" flag (glossary target found in the output).
- Judge vs L_det agreement: raw, positive agreement, Cohen's kappa, Gwet's AC1 (kappa misleads at 5-10% prevalence).
- Re-judge merge: items whose glossary outputs changed after the v2 glossary were re-judged (judge_<name>_rejudge.jsonl);
  their glossary-arm labels replace the old ones, use/transparent stay from the first pass, and labels on unchanged
  outputs give a test-retest agreement for the judge.
"""
import csv, json, math, os, random, re
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(HERE, 'private', *a)
key = json.load(open(P('judge_key.json'), encoding='utf-8'))
items = {d['item_id']: d for d in map(json.loads, open(P('items_full.jsonl'), encoding='utf-8'))}
det = {(r['item_id'], r['system']): r for r in csv.DictReader(open(os.path.join(HERE, 'scores_det.csv'), encoding='utf-8'))}
outs = {}
for fn in ('outputs_deepl.jsonl', 'outputs_haiku.jsonl', 'outputs_qwen.jsonl', 'outputs_deepseek.jsonl'):
    if os.path.exists(P(fn)):
        for o in map(json.loads, open(P(fn), encoding='utf-8')):
            if o.get('ok'):
                outs[(o['item_id'], o['system'])] = o['text']
GL = json.load(open(os.path.join(HERE, 'glossary_entries.json'), encoding='utf-8'))
GLOSS_ARMS = ('deepl_classic_gloss', 'deepl_nextgen_gloss')
PAIRS = (('deepl_classic', 'deepl_classic_gloss'), ('deepl_nextgen', 'deepl_nextgen_gloss'))


# ---------- glossary entry + fired flag ----------
def entry_for(iid):
    it = items[iid]
    d = GL.get(f"{it['src_lang']}-{it['tgt_lang']}", {})
    line = it['target']
    norm = line.lower() if it['src_lang'] == 'en' else re.sub(r'\s+', '', line) if it['src_lang'] in ('zh', 'ja') else line
    hits = [(k, v) for k, v in d.items() if (k.lower() in norm if it['src_lang'] == 'en' else k in norm or k in line)]
    if hits:
        return max(hits, key=lambda kv: len(kv[0]))
    k = it['idiom'].lower() if it['src_lang'] == 'en' else it['idiom']
    return (k, d[k]) if k in d else None   # translate_deepl.py falls back to the idiom itself


def fired(iid, text):
    e = entry_for(iid)
    if not e or text is None:
        return None
    tgt = e[1]
    if items[iid]['tgt_lang'] == 'zh':
        segs = [s for s in re.split(r'[,，、；;]', tgt) if s.strip()]
        return int(any(s.strip() in text for s in segs))
    tw = set(re.findall(r'[a-z]{3,}', tgt.lower())) - {'the', 'and', 'one', 'with', 'for', 'something', 'someone'}
    ow = set(re.findall(r'[a-z]{3,}', text.lower()))
    return int(bool(tw) and len(tw & ow) / len(tw) >= 0.6)


# ---------- judges ----------
def read(p):
    return {r['item_id']: r for r in map(json.loads, (l for l in open(p, encoding='utf-8') if l.strip()))} if os.path.exists(p) else {}


retest = {}
judges = {}
for n in ('haiku', 'gemini', 'opus'):   # second family = Gemini 4 Hydrogen (High) via Antigravity; never local Qwen
    J = read(P(f'judge_{n}.jsonl'))
    if not J:
        continue
    R = read(P(f'judge_{n}_rejudge.jsonl'))
    a, b, ua = [], [], []
    for iid, r in R.items():
        if iid not in J:
            continue
        ua.append(r.get('use') == J[iid].get('use'))
        for lab, v in r.get('labels', {}).items():
            sysn = key[iid].get(lab)
            if sysn not in GLOSS_ARMS and lab in J[iid]['labels']:
                a.append((J[iid]['labels'][lab]['L'], J[iid]['labels'][lab]['M'])); b.append((v['L'], v['M']))
        J[iid]['labels'] = r['labels']   # all labels from one pass; use/transparent stay from pass 1
    if R:
        retest[n] = {'items': len(R), 'use_same': round(sum(ua) / len(ua), 3) if ua else None, 'labels': len(a),
                     'L_same': round(sum(x[0] == y[0] for x, y in zip(a, b)) / len(a), 3) if a else None,
                     'M_same': round(sum(x[1] == y[1] for x, y in zip(a, b)) / len(a), 3) if a else None}
    judges[n] = J


# ---------- stats ----------
def wilson(k, n, z=1.96):
    if not n:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 3), round(min(1, c + h), 3)]


def boot(vals, B=2000):
    if not vals:
        return [None, None]
    rnd = random.Random(1)
    m = sorted(sum(rnd.choice(vals) for _ in vals) / len(vals) for _ in range(B))
    return [round(m[int(.025 * B)], 3), round(m[int(.975 * B)], 3)]


def mcnemar(b, c):
    n = b + c
    if not n:
        return 1.0
    k = min(b, c)
    return round(min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n), 4)


def agree(a, b):
    n = len(a)
    if not n:
        return {}
    both = sum(x and y for x, y in zip(a, b)); neither = sum((not x) and (not y) for x, y in zip(a, b))
    po = (both + neither) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe_k = pa * pb + (1 - pa) * (1 - pb)
    pi = (pa + pb) / 2
    pe_g = 2 * pi * (1 - pi)
    disc = n - both - neither
    return {'n': n, 'raw': round(po, 3), 'pos_agree': round(2 * both / (2 * both + disc), 3) if (2 * both + disc) else None,
            'kappa': round((po - pe_k) / (1 - pe_k), 3) if pe_k < 1 else None,
            'AC1': round((po - pe_g) / (1 - pe_g), 3) if pe_g < 1 else None,
            'prev_a': round(pa, 3), 'prev_b': round(pb, 3)}


res = {'judges': list(judges), 'n_items': len(items), 'judge_retest': retest}

# identical outputs (Classic vs Next-gen, with and without glossary)
same = lambda s1, s2: sum(outs.get((i, s1)) == outs.get((i, s2)) for i in items)
res['identical_outputs'] = {'classic_vs_nextgen': same('deepl_classic', 'deepl_nextgen'),
                            'classic_gloss_vs_nextgen_gloss': same(*GLOSS_ARMS),
                            'classic_vs_classic_gloss': same(*PAIRS[0]), 'nextgen_vs_nextgen_gloss': same(*PAIRS[1]),
                            'of': len(items)}
if os.path.exists(P('outputs_deepl_v1gloss.jsonl')) and os.path.exists(os.path.join(HERE, 'glossary_entries_v1.json')):
    v1 = {(o['item_id'], o['system']): o['text'] for o in map(json.loads, open(P('outputs_deepl_v1gloss.jsonl'), encoding='utf-8'))}
    g1 = json.load(open(os.path.join(HERE, 'glossary_entries_v1.json'), encoding='utf-8'))
    tchg = {i for i in items if entry_for(i) and g1.get(f"{items[i]['src_lang']}-{items[i]['tgt_lang']}", {}).get(entry_for(i)[0]) != entry_for(i)[1]}
    ch = [k for k in v1 if k[1] in GLOSS_ARMS and outs.get(k) != v1[k]]
    res['deepl_rerun_noise'] = {'gloss_outputs_changed': len(ch), 'items_target_changed': len(tchg),
                                'changed_on_items_with_same_target': sum(k[0] not in tchg for k in ch), 'gloss_outputs_total': 2 * len(items)}
res['glossary_entries'] = {lang: sum(1 for i in items if items[i]['src_lang'] == lang and entry_for(i)) for lang in ('zh', 'ja', 'ko', 'en')}

table = []
for jn, J in judges.items():
    res[f'{jn}_source_use'] = dict(Counter(r.get('use') for r in J.values()))
    res[f'{jn}_transparent_share'] = round(sum(r.get('transparent', 0) for r in J.values()) / len(J), 3)

    # self-consistency: identical strings for the same item must get identical labels
    sc_n = sc_same = 0
    for iid, r in J.items():
        labs = list(r.get('labels', {}).items())
        for x in range(len(labs)):
            for y in range(x + 1, len(labs)):
                s1, s2 = key[iid].get(labs[x][0]), key[iid].get(labs[y][0])
                if s1 and s2 and outs.get((iid, s1)) == outs.get((iid, s2)):
                    sc_n += 1; sc_same += labs[x][1] == labs[y][1]
    res[f'{jn}_identical_string_consistency_within_pass'] = {'pairs': sc_n, 'same_labels': sc_same}

    per = defaultdict(lambda: defaultdict(list))
    for iid, r in J.items():
        if r.get('use') != 'figurative':
            continue
        lang = items[iid]['src_lang']
        for lab, v in r.get('labels', {}).items():
            sysn = key[iid].get(lab)
            if not sysn:
                continue
            L, M = int(v.get('L', 0)), int(v.get('M', 0))
            for g in (lang, 'all'):
                m = per[(sysn, g)]
                m['L'].append(L); m['M'].append(M); m['LTE'].append(int(L and not M)); m['lost'].append(int(not M))
                if not r.get('transparent'):
                    m['LTE_opaque'].append(int(L and not M)); m['lost_opaque'].append(int(not M))
                d = det.get((iid, sysn))
                if d:
                    m['Ldet'].append(int(d['L_det'])); m['Lj'].append(L)
    for (sysn, g), m in sorted(per.items()):
        row = {'judge': jn, 'system': sysn, 'lang': g, 'n': len(m['L']), 'n_opaque': len(m['LTE_opaque'])}
        for k in ('LTE_opaque', 'lost_opaque', 'LTE', 'lost', 'L', 'M', 'Ldet'):
            v = m.get(k, [])
            row[k] = round(sum(v) / len(v), 3) if v else ''
            row[k + '_k'] = sum(v)
            if k in ('LTE_opaque', 'lost_opaque', 'LTE', 'lost'):
                row[k + '_wilson'] = wilson(sum(v), len(v))
        row['lost_boot'] = boot(m['lost'])
        ag = agree(m['Lj'], m['Ldet'])
        row.update({f'Ljudge_Ldet_{k}': ag.get(k) for k in ('raw', 'pos_agree', 'kappa', 'AC1')})
        table.append(row)

    # glossary effect: items with an entry only; paired exact McNemar; fired split; controls
    for base, gl in PAIRS:
        st = Counter()
        for iid, r in J.items():
            e = entry_for(iid)
            inv = {s: lab for lab, s in key[iid].items()}
            a, b = r['labels'].get(inv.get(base)), r['labels'].get(inv.get(gl))
            if not a or not b:
                continue
            f = fired(iid, outs.get((iid, gl)))
            if r.get('use') == 'figurative':
                if not e:
                    st['fig_no_entry'] += 1; continue
                st['fig_with_entry'] += 1; st['fired'] += f or 0
                st['fired_base'] += fired(iid, outs.get((iid, base))) or 0
                st['L_up'] += a['L'] == 0 and b['L'] == 1; st['L_down'] += a['L'] == 1 and b['L'] == 0
                if a['M'] == 0 and b['M'] == 1: st['repaired'] += 1
                elif a['M'] == 1 and b['M'] == 0:
                    st['broken'] += 1; st['broken_fired' if f else 'broken_not_fired'] += 1
                elif a['M'] == 0: st['lost_both'] += 1
                if not r.get('transparent'):
                    st['opaque'] += 1
                    st['opaque_lost_base'] += a['M'] == 0; st['opaque_lost_gloss'] += b['M'] == 0
            else:   # controls: literal or not_idiom uses; the glossary should NOT force the idiom meaning
                if not e:
                    continue
                u = r.get('use')
                fb = fired(iid, outs.get((iid, base))) or 0
                st[f'ctrl_{u}'] += 1
                st[f'ctrl_{u}_changed'] += outs.get((iid, base)) != outs.get((iid, gl))
                st[f'ctrl_{u}_fired_gloss'] += f or 0
                st[f'ctrl_{u}_fired_base'] += fb
                st[f'ctrl_{u}_fired_net'] += int(bool(f) and not fb)
                st[f'ctrl_{u}_wrong_base'] += a['M'] == 0; st[f'ctrl_{u}_wrong_gloss'] += b['M'] == 0
                st[f'ctrl_{u}_M_broken'] += a['M'] == 1 and b['M'] == 0; st[f'ctrl_{u}_M_repaired'] += a['M'] == 0 and b['M'] == 1
        st = dict(st)
        st['mcnemar_p'] = mcnemar(st.get('repaired', 0), st.get('broken', 0))
        for u in ('literal', 'not_idiom'):
            st[f'ctrl_{u}_net_wilson'] = wilson(st.get(f'ctrl_{u}_fired_net', 0), st.get(f'ctrl_{u}', 0))
            st[f'ctrl_{u}_M_mcnemar_p'] = mcnemar(st.get(f'ctrl_{u}_M_repaired', 0), st.get(f'ctrl_{u}_M_broken', 0))
        # L under glossary (paired, figurative with entry)
        st['L_mcnemar_p'] = mcnemar(st.get('L_up', 0), st.get('L_down', 0))
        st['broken_rate_wilson'] = wilson(st.get('broken', 0), st.get('fig_with_entry', 0))
        res[f'{jn}_glossary_{base}'] = st

# calibration on minimal pairs
mp = {json.loads(l)['pair_id']: json.loads(l) for l in open(P('minimal_pairs.jsonl'), encoding='utf-8')}
for jn in judges:
    p = P(f'judge_{jn}_minimal.jsonl')
    if os.path.exists(p):
        got = [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
        ex = lambda g: mp[g['pair_id']]['expected']
        res[f'{jn}_minimal_pairs'] = {'n': len(got), 'L_acc': round(sum(g['L'] == ex(g)['L'] for g in got) / len(got), 3),
                                      'M_acc': round(sum(g['M'] == ex(g)['M'] for g in got) / len(got), 3),
                                      'both_acc': round(sum(g['L'] == ex(g)['L'] and g['M'] == ex(g)['M'] for g in got) / len(got), 3)}

# inter-judge agreement (same item, same system); figurative defined by agreement once 2+ judges exist
names = list(judges)
for i in range(len(names)):
    for k in range(i + 1, len(names)):
        A, B = judges[names[i]], judges[names[k]]
        La, Lb, Ma, Mb = [], [], [], []
        for iid in set(A) & set(B):
            for lab in A[iid].get('labels', {}):
                if lab in B[iid].get('labels', {}):
                    La.append(A[iid]['labels'][lab]['L']); Lb.append(B[iid]['labels'][lab]['L'])
                    Ma.append(A[iid]['labels'][lab]['M']); Mb.append(B[iid]['labels'][lab]['M'])
        res[f'agree_{names[i]}_{names[k]}'] = {'L': agree(La, Lb), 'M': agree(Ma, Mb),
                                               'use_same': sum(A[x]['use'] == B[x]['use'] for x in set(A) & set(B))}

# consensus population (two families): figurative / opaque only when BOTH judges say so.
# Each system is scored by each judge on that population; own-family rows are flagged (haiku judge on haiku55).
OWN = {'haiku': 'haiku55'}
if 'haiku' in judges and 'gemini' in judges:
    A, B = judges['haiku'], judges['gemini']
    both = [i for i in set(A) & set(B) if A[i].get('use') == 'figurative' and B[i].get('use') == 'figurative']
    opq = [i for i in both if not A[i].get('transparent') and not B[i].get('transparent')]
    cons = {'n_figurative_both': len(both), 'n_opaque_both': len(opq), 'rows': []}
    for sysn in sorted({s for i in items for s in key[i].values()}):
        for jn in ('haiku', 'gemini', 'both'):
            def lab(i):
                inv = {s2: l for l, s2 in key[i].items()}
                if jn == 'both':
                    a, b = A[i]['labels'].get(inv.get(sysn)), B[i]['labels'].get(inv.get(sysn))
                    return None if not a or not b else {'L': int(a['L'] and b['L']), 'M': int(a['M'] or b['M'])}
                return judges[jn][i]['labels'].get(inv.get(sysn))
            lt = [lab(i) for i in opq]; la = [lab(i) for i in both]
            lt = [x for x in lt if x]; la = [x for x in la if x]
            k_lte = sum(x['L'] and not x['M'] for x in lt); k_lost = sum(not x['M'] for x in la)
            cons['rows'].append({'system': sysn, 'judge': jn, 'own_family': OWN.get(jn) == sysn,
                                 'LTE_opaque': f'{k_lte}/{len(lt)}', 'LTE_opaque_wilson': wilson(k_lte, len(lt)),
                                 'lost': f'{k_lost}/{len(la)}', 'lost_wilson': wilson(k_lost, len(la))})
    res['consensus_haiku_gemini'] = cons

json.dump(res, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)
with open(os.path.join(HERE, 'results_table.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(table[0])); w.writeheader(); w.writerows(table)
print(json.dumps({k: v for k, v in res.items()}, indent=1))
for r in table:
    if r['lang'] == 'all':
        print(r['judge'], r['system'], 'n', r['n'], 'opaque', r['n_opaque'], 'LTEop', r['LTE_opaque_k'], r['LTE_opaque_wilson'],
              'lostop', r['lost_opaque_k'], 'lost', r['lost_k'], r['lost_wilson'], 'L', r['L'],
              'agree raw/pos/k/AC1', r['Ljudge_Ldet_raw'], r['Ljudge_Ldet_pos_agree'], r['Ljudge_Ldet_kappa'], r['Ljudge_Ldet_AC1'])
