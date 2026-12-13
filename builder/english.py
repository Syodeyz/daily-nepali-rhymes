"""Match Nepali words to English words that sound alike at the end (for Nepali–English slant rhymes)."""
import re
from phonetics import is_vowel

NE2CLS = {'a':'A','aa':'AA','i':'I','u':'U','e':'E','o':'O','ai':'AI','au':'AU','ri':'I',
 'k':'k','kh':'k','g':'g','gh':'g','ng':'ng','ts':'ch','tsh':'ch','dz':'j','dzh':'j',
 'T':'t','Th':'t','D':'d','Dh':'d','R':'r','Rh':'r','t':'t','th':'t','d':'d','dh':'d','n':'n',
 'p':'p','ph':'f','b':'b','bh':'b','m':'m','y':'y','r':'r','l':'l','s':'s','h':'h','gy':'g'}
ARPA2CLS = {'AH':'A','AX':'A','AA':'AA','AO':'AA','AE':'E','IY':'I','IH':'I','UW':'U','UH':'U',
 'EY':'E','EH':'E','OW':'O','AY':'AI','AW':'AU','OY':'O','ER':'A',
 'K':'k','G':'g','NG':'ng','CH':'ch','JH':'j','T':'t','D':'d','N':'n','P':'p','F':'f','B':'b',
 'V':'b','M':'m','Y':'y','R':'r','L':'l','S':'s','Z':'s','SH':'s','ZH':'j','HH':'h','TH':'t',
 'DH':'d','W':'b'}
VCLS = {'A','AA','I','U','E','O','AI','AU'}
NEARV = [{'A','AA'},{'I','E'},{'U','O'}]
NEARC = [{'k','g'},{'ch','j'},{'t','d'},{'p','b','f'},{'n','m','ng'},{'r','l'},{'s','ch'}]

def near(a, b, groups):
    return a == b or any(a in g and b in g for g in groups)

def ne_cls(ph):
    out = []
    for p in ph:
        p2 = p.rstrip('~')
        if p2 == 'ri': out += ['r', 'I']
        else: out.append(NE2CLS.get(p2, p2))
    return out

def load_cmu(cmu_path, freq_path, top=25000):
    rank = {}
    for i, line in enumerate(open(freq_path, encoding='utf-8')):
        if i >= top: break
        w = line.split()[0]
        rank[w] = i
    entries = {}
    for line in open(cmu_path, encoding='utf-8'):
        parts = line.split('#')[0].split()
        if not parts: continue
        w = parts[0]
        if '(' in w or w not in rank or len(w) < 3 or not w.isalpha(): continue
        phones = parts[1:]
        cls, stressed_idx = [], None
        for p in phones:
            base = re.sub(r'\d', '', p)
            if p[-1:] in '12' and base in ARPA2CLS and ARPA2CLS[base] in VCLS:
                stressed_idx = len(cls)
            if base == 'ER':
                cls += ['A', 'r']
            else:
                cls.append(ARPA2CLS.get(base, base))
        entries[w] = (cls, stressed_idx, rank[w])
    return entries

def tail_from_vowel(cls, nv):
    """Phonemes from the nv-th vowel counted from the end."""
    seen = 0
    for j in range(len(cls)-1, -1, -1):
        if cls[j] in VCLS:
            seen += 1
            if seen == nv: return cls[j:]
    return None

def english_rhymes(ne_ph, entries, limit=6):
    ne = ne_cls(ne_ph)
    out = []
    for w, (cls, sidx, rk) in entries.items():
        if sidx is None: continue
        best = 0
        for nv in (2, 1):
            a = tail_from_vowel(ne, nv); b = tail_from_vowel(cls, nv)
            if not a or not b or len(a) != len(b): continue
            # the English stressed vowel must fall inside the matched part
            if sidx < len(cls) - len(b): continue
            if a[-1] in VCLS and b[-1] in VCLS and a[-1] != b[-1] and not near(a[-1], b[-1], NEARV): continue
            exact = sum(1 for x, y in zip(a, b) if x == y)
            ok = all(near(x, y, NEARV if x in VCLS else NEARC) for x, y in zip(a, b))
            if ok:
                best = max(best, exact * 10 + nv * 15)
                break
        if best:
            out.append((best - rk / 2500, w))
    out.sort(reverse=True)
    return [w for s, w in out[:limit]]
