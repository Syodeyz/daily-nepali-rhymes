"""Find exact and near rhymes for a Nepali word by comparing pronunciation from the end."""
from phonetics import phonemes, is_vowel

# sounds that are close enough for slant rhymes
NEAR = [{'k','kh','g','gh'},{'ts','tsh','dz','dzh'},{'T','Th','D','Dh','R','Rh'},
        {'t','th','d','dh'},{'p','ph','b','bh'},{'n','m','ng'},{'r','l','R'},
        {'aa','a'},{'i','e'},{'u','o'},{'ai','e'},{'au','o'}]

def close(a, b):
    a2, b2 = a.rstrip('~'), b.rstrip('~')
    if a2 == b2: return True
    return any(a2 in g and b2 in g for g in NEAR)

def vowels_from_end(ph):
    return [p.rstrip('~') for p in reversed(ph) if is_vowel(p)]

def tail(ph):
    """Final vowel plus everything after it."""
    for j in range(len(ph)-1, -1, -1):
        if is_vowel(ph[j]): return ph[j:]
    return ph

def score(a, b):
    """Return (kind, points). Higher is a better rhyme."""
    if a == b: return None, 0
    ta, tb = tail(a), tail(b)
    va, vb = vowels_from_end(a), vowels_from_end(b)
    exact_tail = [p.rstrip('~') for p in ta] == [p.rstrip('~') for p in tb]
    # count identical phonemes from the end
    same = 0
    for x, y in zip(reversed(a), reversed(b)):
        if x.rstrip('~') == y.rstrip('~'): same += 1
        else: break
    # how many vowels match from the end (assonance)
    vmatch = 0
    for x, y in zip(va, vb):
        if x == y: vmatch += 1
        else: break
    if exact_tail and same >= len(ta) + 1 and vmatch >= 2:
        return 'exact', 100 + same * 10 + vmatch * 5
    if exact_tail and vmatch >= 2:
        return 'exact', 80 + same * 10 + vmatch * 5
    if exact_tail and same >= len(ta) + 1:
        return 'exact', 60 + same * 10
    if exact_tail and len(va) == 1:              # one-syllable words like चोट, ओठ
        return 'exact', 70 + same * 10 - 3 * (len(vb) - 1)
    # slant: final sounds close, and the vowel before matches
    if len(ta) == len(tb) and all(close(x, y) for x, y in zip(ta, tb)) and vmatch >= 1:
        near_v = sum(1 for x, y in zip(va[1:3], vb[1:3]) if close(x, y))
        if vmatch < 2 and not (len(va) > 1 and len(vb) > 1 and close(va[1], vb[1])):
            return None, 0   # the vowel before the ending must match or be close
        return 'slant', 40 + vmatch * 8 + near_v * 6
    if vmatch >= 3:
        return 'assonance', 30 + vmatch * 5
    return None, 0
