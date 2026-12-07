"""Build the Paper 3 pilot: idioms in spoken context (YODAS manual subtitles), zh/ja/ko->en and en->zh.

Deterministic: fixed seed string, sorted inputs, hash-ordered choices. Public output holds IDs and dictionary
strings only; subtitle text goes to private/ and is never published.

Run: python -I -X utf8 build_pilot.py
"""
import csv, glob, gzip, hashlib, json, os, re, sys
from collections import defaultdict

SEED = 'idioms_mt_pilot_v1'
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = 'inputs/dictionaries'
NORMS = 'inputs/norms'
YODAS = 'inputs/yodas'
JMDICT = 'inputs/jmdict/jmdict-all-3.6.2.json'
PER_LANG = 70          # top spoken idioms per source language
SHARDS = {'zh': ['zh000'], 'ja': ['ja000'], 'ko': ['ko000'], 'en': ['en000']}   # x000 = manual captions only
STOP = set('''a an the of to in on at by for with from and or but not no be is are was were been being it its this that these
those one ones someone something somebody oneself one's who whom which what as into out up down over off about than then so such
very too also just only all any each every other another some more most much many own same do does did doing have has had
make makes made get gets got go goes went take takes put used use way thing things person people very used etc lit literally
figuratively fig i you he she we they me him her us them my your his our their there here when where how why if can could
would should will shall may might must'''.split()) | set('''abbr abbreviation classifier adjective adverbial adverb
noun verb particle prefix suffix surname variant used name place ethnic group kangxi radical character israel japanese chinese
korean dynasty province county city era measure word sound phonetic transliteration emperor period buddhist old also
modern ancient sb sth component unit kind sort'''.split())

h = lambda *a: hashlib.sha1(('|'.join([SEED] + [str(x) for x in a])).encode('utf-8')).hexdigest()
WORD = re.compile(r"[a-z]{3,}")


def stem(w):
    for suf in ('ies', 'es', 's'):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[:-len(suf)] + ('y' if suf == 'ies' else '')
    return w


def words(text):
    return {stem(w) for w in WORD.findall(re.sub(r"\([^)]*\)", " ", (text or '').lower())) if w not in STOP}


# ---------- dictionaries ----------
CED = re.compile(r'^(\S+)\s+(\S+)\s+\[([^\]]*)\]\s*/(.*)/\s*$')
char_gloss = {}                 # single hanzi -> English content words of its first senses
en2zh = defaultdict(set)        # English word -> Chinese headwords glossed exactly as that word
for line in gzip.open(os.path.join(DATA, 'cedict.txt.gz'), 'rt', encoding='utf-8'):
    m = CED.match(line)
    if not m:
        continue
    trad, simp, py, defs = m.groups()
    if py[:1].isupper():   # proper nouns (Ma3 = Malaysia, surnames, places)
        continue
    senses = [d for d in defs.split('/') if d and not d.startswith(('surname', 'variant of', 'old variant', 'CL:', 'see '))]
    if len(trad) == 1 and senses:
        for ch in {trad, simp}:
            if ch not in char_gloss:   # first entry, first sense, at most two content words
                char_gloss[ch] = set(sorted(words(senses[0]), key=lambda w: senses[0].lower().find(w))[:2])
    for d in senses:
        d2 = re.sub(r"^(to|a|an|the) ", "", re.sub(r"\([^)]*\)", "", d).strip().lower())
        if re.fullmatch(r"[a-z]{3,}", d2) and 1 <= len(simp) <= 3:
            en2zh[stem(d2)].add(simp)

ja_noun = defaultdict(set)      # kanji word -> English words (JMdict first sense)
for w in json.load(open(JMDICT, encoding='utf-8'))['words']:
    if not w.get('kanji') or not w.get('sense'):
        continue
    g = ' '.join(x['text'] for x in w['sense'][0]['gloss'][:3] if x.get('lang', 'eng') == 'eng')
    for k in w['kanji'][:2]:
        if not ja_noun[k['text']]:
            ja_noun[k['text']] = words(g)


def load(lang):
    d = json.load(open(os.path.join(DATA, f'fe_{lang}.json'), encoding='utf-8'))
    return d['items'] if isinstance(d, dict) else d


def norms(lang):
    out = {}
    for r in csv.DictReader(open(os.path.join(NORMS, f'{lang}.csv'), encoding='utf-8')):
        v = int(r['videos'] or 0)
        out[r['item']] = max(v, out.get(r['item'], 0))
        out.setdefault(r['item'].lower(), out[r['item']])
    return out


# ---------- inventories ----------
def hanzi_image(display, gloss_words):
    comp = set().union(*[char_gloss.get(c, set()) for c in display]) if display else set()
    return sorted(comp - gloss_words)


inv = {}   # lang -> list of dict(idiom_id, display, type, gloss_en, keys, image, align_key)
zh_items = load('zh')
zh_by_key = {}
for x in zh_items:
    for k in x[6]:
        zh_by_key.setdefault(k, x)

rows = []
for x in zh_items:
    if x[1] not in ('chengyu', 'idiom') or not x[4] or len(x[0]) < 4 or (x[7] or {}).get('lit_risk'):
        continue
    if not all('\u3400' <= c <= '\u9fff' for c in x[0]):
        continue
    img = hanzi_image(x[0], words(x[4]))
    if len(img) >= 2:
        rows.append(dict(display=x[0], type=x[1], gloss_en=x[4], keys=sorted(set(x[6])), image_en=img,
                         align_key=min(x[6]) if len(x[0]) == 4 else ''))
inv['zh'] = rows

rows = []
for x in load('ja'):
    ex = x[7] if len(x) > 7 and isinstance(x[7], dict) else {}
    if x[1] not in ('yojijukugo', 'idiom') or not x[4] or ex.get('lit_risk') or ex.get('mined_n'):
        continue
    gw = words(x[4])
    if x[1] == 'yojijukugo' and len(x[0]) == 4 and all('\u3400' <= c <= '\u9fff' for c in x[0]):
        img = hanzi_image(x[0], gw)
        z = zh_by_key.get(x[0])
        ak = min(z[6]) if z and len(z[0]) == 4 else ''
        need = 2
    else:
        runs = re.findall(r'[\u3400-\u9fff]+', x[0])
        comp = set()
        for r in runs:
            comp |= ja_noun.get(r) or set().union(*[char_gloss.get(c, set()) for c in r])
        img, ak, need = sorted(comp - gw), '', 1
    keys = sorted({k for k in x[6] if len(k) >= 3})
    if len(img) >= need and keys:
        rows.append(dict(display=x[0], type=x[1], gloss_en=x[4], keys=keys, image_en=img, align_key=ak))
inv['ja'] = rows

rows = []
for x in load('ko'):
    ex = x[7] if len(x) > 7 and isinstance(x[7], dict) else {}
    if ex.get('src') != 'sajaseongeo' or not ex.get('hanja'):
        continue
    z = zh_by_key.get(ex['hanja']) or zh_by_key.get((ex.get('eq') or {}).get('zh', ''))
    gloss = x[4] or (z[4] if z else '')
    if not gloss:
        continue
    img = hanzi_image(ex['hanja'], words(gloss))
    if len(img) >= 2:
        rows.append(dict(display=x[0], type='sajaseongeo', gloss_en=gloss, keys=[x[0]], image_en=img,
                         align_key=min(z[6]) if z and len(z[0]) == 4 else '', hanja=ex['hanja'], def_ko=ex.get('def_ko', '')))
inv['ko'] = rows

gl = json.load(open(os.path.join(DATA, 'fe_en_gloss.json'), encoding='utf-8'))['items']
rows = []
for x in load('en'):
    disp = x[1].lower()
    if x[2] != 'idiom' or disp not in gl or not gl[disp][0]:
        continue
    toks = re.findall(r"[a-z']+", disp)
    if not (2 <= len(toks) <= 5) or "'" in disp or ',' in disp:
        continue
    img = sorted(words(disp) - words(gl[disp][0]))
    img_zh = sorted({z for w in img for z in en2zh.get(w, ())})
    if len(img) >= 2 and img_zh and not (words(disp) & words(gl[disp][0])):
        rows.append(dict(display=disp, type='idiom', gloss_en=gl[disp][0], gloss_zh=gl[disp][1].strip(), keys=[disp],
                         image_en=img, image_zh=img_zh, align_key=''))
inv['en'] = rows

# de-duplicate displays, assign ids
for lang, rows in inv.items():
    seen, out = set(), []
    for r in sorted(rows, key=lambda r: r['display']):
        if r['display'] in seen:
            continue
        seen.add(r['display'])
        r['idiom_id'] = f"{lang}-{h('idiom', lang, r['display'])[:10]}"
        out.append(r)
    inv[lang] = out
    print(lang, 'inventory', len(out), flush=True)


# ---------- scan YODAS manual captions ----------
def scan(lang):
    rows = inv[lang]
    key2 = defaultdict(list)
    for i, r in enumerate(rows):
        for k in r['keys']:
            key2[k if lang != 'en' else tuple(k.split())].append(i)
    lens = sorted({len(k) for k in key2})
    hits = defaultdict(list)    # idiom index -> [(file, line_no, utt_id)]
    nlines = 0
    for shard in SHARDS[lang]:
        for fn in sorted(glob.glob(f'{YODAS}/{shard}/text/*.txt')):
            for ln, line in enumerate(open(fn, encoding='utf-8', errors='replace')):
                uid, _, text = line.rstrip('\n').partition(' ')
                nlines += 1
                if lang == 'en':
                    t = re.findall(r"[a-z']+", text.lower())
                    found = {i for n in lens for s in range(len(t) - n + 1) for i in key2.get(tuple(t[s:s + n]), ())}
                else:
                    t = re.sub(r'\s+', '' if lang in ('zh', 'ja') else ' ', text)
                    found = {i for n in lens for s in range(len(t) - n + 1) for i in key2.get(t[s:s + n], ())}
                for i in found:
                    hits[i].append((fn, ln, uid))
    print(lang, 'lines scanned', nlines, 'idioms hit', len(hits), flush=True)
    return hits


def video(uid):
    return uid.rsplit('-', 3)[0]


items, census = [], {}
for lang in ['zh', 'ja', 'ko', 'en']:
    nm = norms(lang)
    hits = scan(lang)
    cand = []
    for i, occ in hits.items():
        r = inv[lang][i]
        vids = nm.get(r['display'], nm.get(r['display'].lower()))
        own_vids = len({video(u) for _, _, u in occ})
        v = vids if vids is not None else own_vids
        r.update(norms_videos=vids if vids is not None else '', own_videos=own_vids, own_hits=len(occ),
                 freq_bin='frequent' if v >= 3 else 'rare')
        cand.append((r, occ))
    census[lang] = {'inventory': len(inv[lang]), 'idioms_heard_manual_captions': len(cand),
                    'frequent': sum(1 for r, _ in cand if r['freq_bin'] == 'frequent'),
                    'rare': sum(1 for r, _ in cand if r['freq_bin'] == 'rare')}
    # Paper 3 design (prior-art reports): the most-heard spoken idioms, ranked by LBU videos-with-a-hit,
    # ties broken by hash; one context per idiom, at most one item per video.
    used_videos, top = set(), []
    def spoken(r):
        return r['norms_videos'] if r['norms_videos'] != '' else r['own_videos']
    for r, occ in sorted(cand, key=lambda c: (-spoken(c[0]), h('pick', lang, c[0]['display']))):
        if len(top) >= PER_LANG:
            break
        for fn, ln, uid in sorted(occ, key=lambda o: h('occ', o[2])):
            if video(uid) not in used_videos:
                used_videos.add(video(uid)); top.append((r, fn, ln, uid)); break
    for i, (r, fn, ln, uid) in enumerate(top):
        r['spoken_rank'] = i + 1
        items.append((lang, r, fn, ln, uid))
    picked = {'top': top}
    census[lang]['picked'] = {b: len(v) for b, v in picked.items()}
    print(lang, census[lang], flush=True)

# ---------- contexts (private) ----------
cache = {}
pub, priv = [], []
for lang, r, fn, ln, uid in items:
    if fn not in cache:
        cache[fn] = [l.rstrip('\n').partition(' ') for l in open(fn, encoding='utf-8', errors='replace')]
    L = cache[fn]
    vid = video(uid)
    lo = ln
    while lo > 0 and ln - lo < 2 and video(L[lo - 1][0]) == vid:
        lo -= 1
    hi = ln
    while hi + 1 < len(L) and hi - ln < 1 and video(L[hi + 1][0]) == vid:
        hi += 1
    item_id = f"p3-{lang}-{h('item', uid, r['display'])[:8]}"
    tgt = 'zh' if lang == 'en' else 'en'
    pub.append(dict(item_id=item_id, src_lang=lang, tgt_lang=tgt, idiom_id=r['idiom_id'], idiom=r['display'],
                    idiom_type=r['type'], align_key=r['align_key'], spoken_rank=r['spoken_rank'], freq_bin=r['freq_bin'], norms_videos=r['norms_videos'],
                    own_hits=r['own_hits'], own_videos=r['own_videos'], utt_id=uid, ctx_first_id=L[lo][0], ctx_last_id=L[hi][0],
                    shard=fn.replace('\\', '/').split('/')[-3]))
    priv.append(dict(item_id=item_id, src_lang=lang, tgt_lang=tgt, idiom=r['display'], gloss_en=r['gloss_en'],
                     gloss_zh=r.get('gloss_zh', ''), image_en=r['image_en'], image_zh=r.get('image_zh', []),
                     hanja=r.get('hanja', ''), def_ko=r.get('def_ko', ''),
                     context_before=[L[i][2] for i in range(lo, ln)], target=L[ln][2],
                     context_after=[L[i][2] for i in range(ln + 1, hi + 1)]))

pub.sort(key=lambda d: d['item_id']); priv.sort(key=lambda d: d['item_id'])
with open(os.path.join(HERE, 'pilot_items.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(pub[0])); w.writeheader(); w.writerows(pub)
with open(os.path.join(HERE, 'private', 'items_full.jsonl'), 'w', encoding='utf-8') as f:
    for d in priv:
        f.write(json.dumps(d, ensure_ascii=False) + '\n')
# idiom metadata is dictionary text only (CC BY-SA), safe to publish
with open(os.path.join(HERE, 'idioms_meta.jsonl'), 'w', encoding='utf-8') as f:
    for lang, r, *_ in items:
        f.write(json.dumps({k: r.get(k, '') for k in ('idiom_id', 'display', 'type', 'gloss_en', 'gloss_zh', 'image_en', 'image_zh',
                                                      'align_key', 'hanja', 'freq_bin', 'norms_videos')} | {'lang': lang},
                           ensure_ascii=False) + '\n')
json.dump(census, open(os.path.join(HERE, 'census.json'), 'w'), indent=1)
print('items', len(pub))
