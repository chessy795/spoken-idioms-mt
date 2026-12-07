"""Build blinded judge input: per item, idiom + dictionary meaning + source line (+context) + all system outputs,
shuffled deterministically and labelled A, B, C... The key from labels to systems stays in private/judge_key.json.
Also writes a minimal-pair pre-audit set (meaning rendering vs image-word rendering) for checking judges.
"""
import hashlib, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(HERE, 'private', *a)
items = [json.loads(l) for l in open(P('items_full.jsonl'), encoding='utf-8')]
outs = {}
for fn in ('outputs_deepl.jsonl', 'outputs_haiku.jsonl', 'outputs_qwen.jsonl', 'outputs_deepseek.jsonl'):
    if os.path.exists(P(fn)):
        for l in open(P(fn), encoding='utf-8'):
            o = json.loads(l)
            if o.get('ok'):
                outs.setdefault(o['item_id'], {})[o['system']] = o['text']
key, recs = {}, []
for it in items:
    cands = sorted(outs.get(it['item_id'], {}).items(), key=lambda kv: hashlib.sha1((it['item_id'] + kv[0]).encode()).hexdigest())
    labels = {}
    for i, (sysname, txt) in enumerate(cands):
        labels[chr(65 + i)] = txt
        key.setdefault(it['item_id'], {})[chr(65 + i)] = sysname
    recs.append({'item_id': it['item_id'], 'source_lang': it['src_lang'], 'target_lang': it['tgt_lang'], 'idiom': it['idiom'],
                 'dictionary_meaning': it['gloss_zh'] if it['tgt_lang'] == 'zh' and it['gloss_zh'] else it['gloss_en'],
                 'context_before': it['context_before'], 'source_line': it['target'], 'context_after': it['context_after'],
                 'translations': labels})
with open(P('judge_input.jsonl'), 'w', encoding='utf-8') as f:
    for r in recs:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
json.dump(key, open(P('judge_key.json'), 'w', encoding='utf-8'), indent=0)

# minimal pairs: 40 idioms (10 per source language), meaning rendering (L=0, M=1) vs image rendering (L=1, M=0)
pairs = []
for lang in ('zh', 'ja', 'ko', 'en'):
    sel = sorted([it for it in items if it['src_lang'] == lang and len(it['image_en']) >= 2],
                 key=lambda it: hashlib.sha1(('mp' + it['item_id']).encode()).hexdigest())[:10]
    for it in sel:
        if it['tgt_lang'] == 'en':
            meaning = re.split(r'[;/]', re.sub(r'\([^)]*\)', '', it['gloss_en']))[0].strip()
            image = ' '.join(it['image_en'][:4])
        else:
            meaning = re.split(r'[;；,，]', it['gloss_zh'] or '')[0].strip() or it['gloss_en']
            image = ''.join(it['image_zh'][:3])
        for kind, txt in (('meaning', meaning), ('image', image)):
            pairs.append({'pair_id': f"mp-{it['item_id']}-{kind}", 'idiom': it['idiom'], 'source_lang': lang, 'target_lang': it['tgt_lang'],
                          'dictionary_meaning': it['gloss_zh'] if it['tgt_lang'] == 'zh' and it['gloss_zh'] else it['gloss_en'],
                          'rendering': txt, 'expected': {'meaning': {'L': 0, 'M': 1}, 'image': {'L': 1, 'M': 0}}[kind]})
with open(P('minimal_pairs.jsonl'), 'w', encoding='utf-8') as f:
    for r in pairs:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('judge records', len(recs), 'systems per item', max(len(v) for v in outs.values()) if outs else 0, 'minimal pairs', len(pairs))
