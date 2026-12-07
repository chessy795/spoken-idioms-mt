"""Glossary target cleaning (v2). Picks the figurative meaning segment of a dictionary gloss:
- "synonym of X (..., "meaning")" -> the quoted meaning
- drops POS prefixes (n. v. adj.) and segments that are lit./variant/see/abbr
- prefers a segment marked (fig.)
- skips a first segment that just spells out the characters' own senses (>= 2 content words shared with the
  CEDICT single-character senses of the idiom's hanzi), e.g. 一馬當先 "to gallop at the head" -> "to take the lead"
"""
import gzip, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_pilot_words import words   # noqa: E402
DATA = 'inputs/dictionaries'
CED = re.compile(r'^(\S+)\s+(\S+)\s+\[([^\]]*)\]\s*/(.*)/\s*$')
POS = re.compile(r"^(n|v|vt|vi|adj|adv|phr|int|idiom|fig)\.\s*", re.I)
SKIP = re.compile(r'^(lit\b|literally|synonym|variant|see |abbr|cf\.)', re.I)
_char = None
_phrase = {}


def char_words():
    global _char
    if _char is None:
        _char = {}
        for line in gzip.open(os.path.join(DATA, 'cedict.txt.gz'), 'rt', encoding='utf-8'):
            m = CED.match(line)
            if not m or m.group(3)[:1].isupper():
                continue
            trad, simp, _, defs = m.groups()
            if len(trad) > 1:
                _phrase.setdefault(trad, '; '.join(d for d in defs.split('/') if d))
            if len(trad) == 1:
                for d in defs.split('/'):
                    if d and not d.startswith(('surname', 'variant of', 'old variant', 'CL:', 'see ')):
                        for ch in {trad, simp}:
                            _char.setdefault(ch, set()).update(words(d))
    return _char


def short_meaning(text, hanzi=''):
    t = (text or '').strip().strip('"')
    m = re.search(r'synonym of .*?[“"]([^”"]*[a-z][^”"]*)[”"]', t)
    if m:
        t = m.group(1)
    elif t.startswith('synonym of '):
        char_words()
        hw = t.split()[2] if len(t.split()) > 2 else ''
        t = _phrase.get(hw, t)
    segs = []
    for s in re.split(r'[;；/]|, (?=to )', t):
        fig = bool(re.search(r'\(fig', s))
        s = POS.sub('', re.sub(r'\([^)]*\)', '', s).strip(' .,;，、"')).strip(' .,;，、')
        if s and not SKIP.match(s):
            segs.append((s, fig))
    if not segs:
        return ''
    figs = [s for s, f in segs if f]
    if figs:
        return figs[0][:120]
    if hanzi and len(segs) > 1:
        cw = set().union(*(char_words().get(c, set()) for c in hanzi))
        for s, _ in segs[:3]:
            if len(words(s) & cw) < 2:
                return s[:120]
    return segs[0][0][:120]
