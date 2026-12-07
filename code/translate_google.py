"""Google Cloud Translation, Basic (v2, NMT) on the 280 pilot items. API key from private/google_translate_key (never printed).
v2 has no context field and no glossary (v3 needs OAuth), so the target line is sent alone. Cached in private/cache/google.
Run: python -I -X utf8 translate_google.py
"""
import hashlib, html, json, os, time, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
KEY = open('private/google_translate_key').read().strip()
URL = 'https://translation.googleapis.com/language/translate/v2?key=' + KEY
CACHE = os.path.join(HERE, 'private', 'cache', 'google'); os.makedirs(CACHE, exist_ok=True)
TGT = {'en': 'en', 'zh': 'zh-CN'}
items = [json.loads(l) for l in open(os.path.join(HERE, 'private', 'items_full.jsonl'), encoding='utf-8')]
out = open(os.path.join(HERE, 'private', 'outputs_google.jsonl'), 'w', encoding='utf-8')
n = chars = 0
for it in items:
    req = {'q': [it['target']], 'source': it['src_lang'], 'target': TGT[it['tgt_lang']], 'format': 'text', 'model': 'nmt'}
    fn = os.path.join(CACHE, hashlib.sha1(json.dumps([req, it['item_id']], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20] + '.json')
    if os.path.exists(fn):
        res = json.load(open(fn, encoding='utf-8'))
    else:
        for attempt in range(5):
            try:
                r = json.load(urllib.request.urlopen(urllib.request.Request(URL, data=json.dumps(req).encode(),
                                                     headers={'Content-Type': 'application/json'}), timeout=60))
                res = {'ok': True, 'text': html.unescape(r['data']['translations'][0]['translatedText']), 'ts': time.strftime('%Y-%m-%dT%H:%M:%S')}
                break
            except urllib.error.HTTPError as e:
                res = {'ok': False, 'err': f'{e.code}'}
                if e.code in (429, 500, 503):
                    time.sleep(2 * (attempt + 1)); continue
                break
        json.dump(res, open(fn, 'w', encoding='utf-8'), ensure_ascii=False)
        n += 1; chars += len(it['target'])
    out.write(json.dumps({'item_id': it['item_id'], 'system': 'google_nmt', **res}, ensure_ascii=False) + '\n')
out.close()
print('new calls', n, 'chars', chars)
