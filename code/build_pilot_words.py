"""Word helpers shared by build_pilot.py and the scorers."""
import hashlib, re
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


