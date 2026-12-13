"""Chhanda-based rhyme scoring: the first and the last syllable must rhyme."""
from chhanda import aksharas, sound, is_guru

NEAR_CONS = [set('कखगघ'), set('चछजझ'), set('टठडढ'), set('तथदध'), set('पफबभ'), set('नमन'), set('रल'), set('यए')]
NEAR_V = [{'a', 'aa'}, {'i', 'e'}, {'u', 'o'}, {'ai', 'e'}, {'au', 'o'}]

def near_cons(a, b):
    if a == b: return True
    if len(a) != 1 or len(b) != 1: return a[-1:] == b[-1:]
    return any(a in g and b in g for g in NEAR_CONS)

def near_v(a, b):
    return a == b or any(a in g and b in g for g in NEAR_V)

class Word:
    __slots__ = ('syl', 'snd', 'pat')
    def __init__(self, w):
        self.syl = aksharas(w)
        self.snd = [sound(s) for s in self.syl]
        self.pat = ''.join('ऽ' if is_guru(s) else '।' for s in self.syl)

def score(q, c):
    """Return (kind, points). kind: 'perfect' (first+last rhyme, same length), 'strong', or None."""
    nq, nc = len(q.snd), len(c.snd)
    if nq < 1 or nc < 1 or abs(nq - nc) > 1: return None, 0
    (qo1, qv1, qc1), (co1, cv1, cc1) = q.snd[0], c.snd[0]
    (qoL, qvL, qcL), (coL, cvL, ccL) = q.snd[-1], c.snd[-1]
    pts = 0
    # last syllable: same vowel and same (or close) consonant
    if qvL != cvL: return None, 0
    if qoL == coL and qcL == ccL: pts += 40; last_exact = True
    elif near_cons(qoL, coL) and qcL == ccL: pts += 22; last_exact = False
    else: return None, 0
    if nq == 1 or nc == 1:
        return ('perfect' if last_exact else 'strong'), pts + (20 if nq == nc else 0)
    # first syllable: vowel must rhyme
    if qv1 == cv1:
        pts += 30
        if qc1 == cc1: pts += 6           # same closing sound (सम्- / कल्-)
        if q.pat[0] == c.pat[0]: pts += 4  # same weight (laghu/guru)
        first_exact = True
    elif near_v(qv1, cv1):
        pts += 10; first_exact = False
    else:
        return None, 0
    if nq == nc:
        pts += 20
        for k in range(1, nq - 1):
            if q.snd[k][1] == c.snd[k][1]: pts += 6
        if q.pat == c.pat: pts += 10
    kind = 'perfect' if (first_exact and last_exact and nq == nc) else 'strong'
    return kind, pts
