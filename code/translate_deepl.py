"""DeepL arm of the Paper 3 pilot: Classic (latency_optimized) vs Next-gen (quality_optimized), each without and
with an idiom glossary (idiom surface form -> dictionary meaning). Context lines go in DeepL's `context` field.
Key is read from private/deepl_key (never printed). Raw responses cached in private/cache/deepl.
Run: python -I -X utf8 translate_deepl.py
"""
import hashlib, json, os, re, time, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
KEY = open('private/deepl_key').read().strip()
BASE = 'https://api-free.deepl.com/v2/'
CACHE = os.path.join(HERE, 'private', 'cache', 'deepl'); os.makedirs(CACHE, exist_ok=True)
SRC = {'zh': 'ZH', 'ja': 'JA', 'ko': 'KO', 'en': 'EN'}
TGT = {'en': 'EN-US', 'zh': 'ZH-HANS'}
DATA = 'inputs/dictionaries'


def call(path, data=None, method=None):
    for attempt in range(6):
        req = urllib.request.Request(BASE + path, data=json.dumps(data).encode() if data is not None else None, method=method,
                                     headers={'Authorization': 'DeepL-Auth-Key ' + KEY, 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(2 ** attempt); continue
            raise RuntimeError(f'{e.code} {e.read()[:300]!r}')
    raise RuntimeError('retries exhausted')


import sys  # noqa: E402
sys.path.insert(0, HERE)
from gloss_clean import short_meaning as _sm  # noqa: E402  (v2: figurative segment, see gloss_clean.py)


items = [json.loads(l) for l in open(os.path.join(HERE, 'private', 'items_full.jsonl'), encoding='utf-8')]

# surface form of the idiom actually present in each target line (keys from the inventory)
keys = {}
for lang in ('zh', 'ja', 'ko', 'en'):
    d = json.load(open(os.path.join(DATA, f'fe_{lang}.json'), encoding='utf-8'))
    for x in (d['items'] if isinstance(d, dict) else d):
        disp = x[1].lower() if lang == 'en' else x[0]
        keys.setdefault((lang, disp), set()).update([disp] if lang == 'en' else x[6])

glossary_entries = {}   # (src, tgt) -> {surface: meaning}
for it in items:
    line = it['target']
    surf = [k for k in sorted(keys.get((it['src_lang'], it['idiom']), {it['idiom']}), key=len, reverse=True)
            if (k.lower() in line.lower() if it['src_lang'] == 'en' else k in re.sub(r'\s+', '' if it['src_lang'] in ('zh', 'ja') else ' ', line) or k in line)]
    s = surf[0] if surf else it['idiom']
    it['surface'] = s
    m = _sm(it['gloss_zh'] if it['tgt_lang'] == 'zh' else it['gloss_en'], it.get('hanja') or (it['idiom'] if it['src_lang'] in ('zh', 'ja') else ''))
    if m and '\t' not in s and '\n' not in m:
        glossary_entries.setdefault((it['src_lang'], it['tgt_lang']), {})[s] = m

# Free plan allows one glossary: one v3 multilingual glossary holding a dictionary per language pair.
# Only our own p3pilot-* glossaries are deleted.
BASE3 = BASE.replace('/v2/', '/v3/')
for ver in (BASE, BASE3):   # v3 glossaries are not listed by v2
    hdr = {'Authorization': 'DeepL-Auth-Key ' + KEY}
    for g in json.load(urllib.request.urlopen(urllib.request.Request(ver + 'glossaries', headers=hdr), timeout=60)).get('glossaries', []):
        if g['name'].startswith('p3pilot-'):
            urllib.request.urlopen(urllib.request.Request(ver + 'glossaries/' + g['glossary_id'], headers=hdr, method='DELETE'), timeout=60)
dicts = [{'source_lang': s, 'target_lang': t, 'entries': '\n'.join(f'{a}\t{b}' for a, b in sorted(ent.items())), 'entries_format': 'tsv'}
         for (s, t), ent in sorted(glossary_entries.items())]
BASE3 = BASE.replace('/v2/', '/v3/')
req = urllib.request.Request(BASE3 + 'glossaries', data=json.dumps({'name': 'p3pilot-all', 'dictionaries': dicts}).encode(),
                             headers={'Authorization': 'DeepL-Auth-Key ' + KEY, 'Content-Type': 'application/json'})
g = json.load(urllib.request.urlopen(req, timeout=60))
print('glossary', [(d['source_lang'], d['target_lang'], d['entry_count']) for d in g['dictionaries']], flush=True)
gloss_ids = {k: g['glossary_id'] for k in glossary_entries}
json.dump({f'{s}-{t}': ent for (s, t), ent in glossary_entries.items()},
          open(os.path.join(HERE, 'glossary_entries.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

ARMS = [('deepl_classic', 'latency_optimized', False), ('deepl_nextgen', 'quality_optimized', False),
        ('deepl_classic_gloss', 'latency_optimized', True), ('deepl_nextgen_gloss', 'quality_optimized', True)]
out = open(os.path.join(HERE, 'private', 'outputs_deepl.jsonl'), 'w', encoding='utf-8')
n = 0
for it in items:
    ctx = ' '.join(it['context_before'] + it['context_after'])
    for arm, model, use_g in ARMS:
        req = {'text': [it['target']], 'source_lang': SRC[it['src_lang']], 'target_lang': TGT[it['tgt_lang']], 'model_type': model}
        if ctx:
            req['context'] = ctx
        if use_g:
            req['glossary_id'] = gloss_ids.get((it['src_lang'], it['tgt_lang']))
        hkey = hashlib.sha1(json.dumps([req, it['item_id'], arm], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]
        fn = os.path.join(CACHE, hkey + '.json')
        if os.path.exists(fn):
            res = json.load(open(fn, encoding='utf-8'))
        else:
            try:
                r = call('translate', req)
                res = {'ok': True, 'text': r['translations'][0]['text'], 'model_type_used': r['translations'][0].get('model_type_used'),
                       'ts': time.strftime('%Y-%m-%dT%H:%M:%S')}
            except RuntimeError as e:
                res = {'ok': False, 'err': str(e)}
            json.dump(res, open(fn, 'w', encoding='utf-8'), ensure_ascii=False)
            n += 1
        out.write(json.dumps({'item_id': it['item_id'], 'system': arm, **res}, ensure_ascii=False) + '\n')
out.close()
print('new calls', n, 'usage', call('usage'))
