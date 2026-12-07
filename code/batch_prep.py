"""Deterministic preparation of the later judging batches and the Opus adjudication inputs (reproduces the private/ files).
  python -I -X utf8 batch_prep.py judge new     -> judge_input_new.jsonl + judge_key_new.json  (Google NMT + local models)
  python -I -X utf8 batch_prep.py judge line    -> judge_input_line.jsonl + judge_key_line.json (DeepL line-only)
  python -I -X utf8 batch_prep.py adjud 1|new|line -> adjudicate_input[_TAG].jsonl + adjudicate_key[_TAG].json
Adjudication sample: every unique (item, string) where Haiku and Gemini disagree on L or M, plus 40 agreed strings
(seeded: batch 1 = 7, new = 11, line = 13), shuffled with the same seed. Batch 1 also requires use figurative or literal by
at least one judge.
"""
import hashlib, json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(HERE, 'private', *a)
rd = lambda p: [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
items = rd(P('items_full.jsonl'))
FILES = {'new': ('outputs_local.jsonl', 'outputs_google.jsonl'), 'line': ('outputs_deepl_lineonly.jsonl',)}
SEED = {'1': 7, 'new': 11, 'line': 13}


def judge(tag):
    outs = {}
    for fn in FILES[tag]:
        for o in rd(P(fn)):
            if o.get('ok'):
                outs.setdefault(o['item_id'], {})[o['system']] = o['text']
    key = {}
    with open(P(f'judge_input_{tag}.jsonl'), 'w', encoding='utf-8') as f:
        for it in items:
            c = sorted(outs[it['item_id']].items(), key=lambda kv: hashlib.sha1((tag + it['item_id'] + kv[0]).encode()).hexdigest())
            labs = {}
            for i, (s, t) in enumerate(c):
                labs[chr(65 + i)] = t; key.setdefault(it['item_id'], {})[chr(65 + i)] = s
            f.write(json.dumps({'item_id': it['item_id'], 'source_lang': it['src_lang'], 'target_lang': it['tgt_lang'], 'idiom': it['idiom'],
                                'dictionary_meaning': it['gloss_zh'] if it['tgt_lang'] == 'zh' and it['gloss_zh'] else it['gloss_en'],
                                'context_before': it['context_before'], 'source_line': it['target'], 'context_after': it['context_after'],
                                'translations': labs}, ensure_ascii=False) + '\n')
    json.dump(key, open(P(f'judge_key_{tag}.json'), 'w', encoding='utf-8'), indent=0)


def adjud(tag):
    sfx = '' if tag == '1' else '_' + tag
    inp = {r['item_id']: r for r in rd(P(f'judge_input{sfx}.jsonl'))}
    H = {r['item_id']: r for r in rd(P(f'judge_haiku{sfx}.jsonl'))}
    if tag == '1':
        for r in rd(P('judge_haiku_rejudge.jsonl')):
            H[r['item_id']]['labels'] = r['labels']
    G = {r['item_id']: r for r in rd(P(f'judge_gemini{sfx}.jsonl'))}
    dis, agr = [], []
    for iid, r in inp.items():
        if tag == '1' and not ({'figurative', 'literal'} & {H[iid]['use'], G[iid]['use']}):
            continue
        seen = set()
        for lab, txt in r['translations'].items():
            if txt in seen:
                continue
            seen.add(txt)
            h, g = H[iid]['labels'][lab], G[iid]['labels'][lab]
            (dis if (h['L'], h['M']) != (g['L'], g['M']) else agr).append((iid, lab, txt))
    rnd = random.Random(SEED[tag]); cases = dis + rnd.sample(agr, min(40, len(agr))); rnd.shuffle(cases)
    k = {}
    pre = {'1': 'c', 'new': 'n', 'line': 'l'}[tag]
    with open(P(f'adjudicate_input{sfx}.jsonl'), 'w', encoding='utf-8') as f:
        for n, (iid, lab, txt) in enumerate(cases):
            cid = f'{pre}{n:03d}'; r = inp[iid]
            k[cid] = {'item_id': iid, 'label': lab, 'disagreement': (iid, lab, txt) in dis}
            f.write(json.dumps({'case_id': cid, 'idiom': r['idiom'], 'dictionary_meaning': r['dictionary_meaning'], 'source_language': r['source_lang'],
                                'target_language': r['target_lang'], 'context_before': r['context_before'], 'source_line': r['source_line'],
                                'context_after': r['context_after'], 'translation': txt}, ensure_ascii=False) + '\n')
    json.dump(k, open(P(f'adjudicate_key{sfx}.json'), 'w', encoding='utf-8'), indent=0)
    print(tag, 'disagreements', len(dis), 'cases', len(cases))


if __name__ == '__main__':
    {'judge': judge, 'adjud': adjud}[sys.argv[1]](sys.argv[2])
