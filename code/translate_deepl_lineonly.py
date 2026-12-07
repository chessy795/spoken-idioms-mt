"""DeepL Classic + Next-gen WITHOUT the context field (line only), to match Google NMT and the local models.
No glossary. Key from private/deepl_key (never printed). Cached in private/cache/deepl.
Run: python -I -X utf8 translate_deepl_lineonly.py
"""
import hashlib, json, os, time, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
KEY = open('private/deepl_key').read().strip()
BASE = 'https://api-free.deepl.com/v2/'
CACHE = os.path.join(HERE, 'private', 'cache', 'deepl')
SRC = {'zh': 'ZH', 'ja': 'JA', 'ko': 'KO', 'en': 'EN'}
TGT = {'en': 'EN-US', 'zh': 'ZH-HANS'}


def call(path, data=None):
    for attempt in range(6):
        req = urllib.request.Request(BASE + path, data=json.dumps(data).encode() if data is not None else None,
                                     headers={'Authorization': 'DeepL-Auth-Key ' + KEY, 'Content-Type': 'application/json'})
        try:
            return json.load(urllib.request.urlopen(req, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 503, 529):
                time.sleep(2 * (attempt + 1)); continue
            raise RuntimeError(f'HTTP {e.code}')
    raise RuntimeError('retries exhausted')


items = [json.loads(l) for l in open(os.path.join(HERE, 'private', 'items_full.jsonl'), encoding='utf-8')]
out = open(os.path.join(HERE, 'private', 'outputs_deepl_lineonly.jsonl'), 'w', encoding='utf-8')
n = 0
for it in items:
    for arm, model in (('deepl_classic_line', 'latency_optimized'), ('deepl_nextgen_line', 'quality_optimized')):
        req = {'text': [it['target']], 'source_lang': SRC[it['src_lang']], 'target_lang': TGT[it['tgt_lang']], 'model_type': model}
        fn = os.path.join(CACHE, hashlib.sha1(json.dumps([req, it['item_id'], arm], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20] + '.json')
        if os.path.exists(fn):
            res = json.load(open(fn, encoding='utf-8'))
        else:
            try:
                r = call('translate', req)
                res = {'ok': True, 'text': r['translations'][0]['text'], 'model_type_used': r['translations'][0].get('model_type_used'), 'ts': time.strftime('%Y-%m-%dT%H:%M:%S')}
            except RuntimeError as e:
                res = {'ok': False, 'err': str(e)}
            json.dump(res, open(fn, 'w', encoding='utf-8'), ensure_ascii=False); n += 1
        out.write(json.dumps({'item_id': it['item_id'], 'system': arm, **res}, ensure_ascii=False) + '\n')
out.close()
print('new calls', n, 'usage', call('usage'))
