"""Rough Nepali pronunciation from Devanagari, for rhyme matching.
Nepali doesn't distinguish vowel length in speech, so इ/ई and उ/ऊ merge;
श/ष/स merge; व is usually b/w; the final inherent 'a' is mostly silent."""
VIRAMA = '्'
CONS = {
 'क':'k','ख':'kh','ग':'g','घ':'gh','ङ':'ng','च':'ts','छ':'tsh','ज':'dz','झ':'dzh','ञ':'n',
 'ट':'T','ठ':'Th','ड':'D','ढ':'Dh','ण':'n','त':'t','थ':'th','द':'d','ध':'dh','न':'n',
 'प':'p','फ':'ph','ब':'b','भ':'bh','म':'m','य':'y','र':'r','ल':'l','व':'b','श':'s',
 'ष':'s','स':'s','ह':'h','ड़':'R','ढ़':'Rh','क्ष':'tsh','ज्ञ':'gy',
}
VOW = {'अ':'a','आ':'aa','इ':'i','ई':'i','उ':'u','ऊ':'u','ऋ':'ri','ए':'e','ऐ':'ai','ओ':'o','औ':'au','अं':'a'}
MATRA = {'ा':'aa','ि':'i','ी':'i','ु':'u','ू':'u','ृ':'ri','े':'e','ै':'ai','ो':'o','ौ':'au'}
NASAL = {'ं','ँ'}
VOWELS = {'a','aa','i','u','e','ai','o','au','ri'}

def phonemes(word):
    w = word.replace('़','')  # nukta
    out = []  # list of phoneme strings; vowels may carry '~' for nasal
    i = 0
    n = len(w)
    while i < n:
        ch = w[i]
        if ch in CONS:
            out.append(CONS[ch]); i += 1
            if i < n and w[i] == VIRAMA:
                i += 1; continue
            if i < n and w[i] in MATRA:
                out.append(MATRA[w[i]]); i += 1
            else:
                out.append('a')
        elif ch in VOW:
            out.append(VOW[ch]); i += 1
        elif ch in NASAL and out:
            if out[-1] in VOWELS: out[-1] += '~'
            else: out.append('n')
            i += 1
        elif ch == 'ः':
            out.append('h'); i += 1
        else:
            i += 1
    # drop final inherent 'a' after a single consonant (घर -> ghar), keep after conjunct (मित्र -> mitra)
    if len(out) >= 3 and out[-1] == 'a' and out[-2] not in VOWELS and out[-3] in VOWELS | {v+'~' for v in VOWELS}:
        if not word.endswith(('य',)):
            out.pop()
    return out

def is_vowel(p):
    return p.rstrip('~') in VOWELS

def syllables(ph):
    """Group into syllables: onset* vowel coda (coda only at word end or before a cluster)."""
    syl, cur = [], []
    for idx, p in enumerate(ph):
        cur.append(p)
        if is_vowel(p):
            # take one following consonant as coda if a cluster follows or word ends
            syl.append(cur); cur = []
    if cur:
        if syl: syl[-1].extend(cur)
        else: syl.append(cur)
    # move a consonant to coda when the next syllable starts with 2+ consonants
    for k in range(len(syl)-1):
        nxt = syl[k+1]
        cons = 0
        for p in nxt:
            if is_vowel(p): break
            cons += 1
        if cons >= 2:
            syl[k].append(nxt.pop(0))
    return syl

def roman(word):
    s = ''.join(phonemes(word))
    return (s.replace('aa','ā').replace('~','̃').replace('ts','ch').replace('dz','j')
             .replace('T','ṭ').replace('D','ḍ').replace('R','ṛ'))

def rime(syl):
    """Vowel + coda of a syllable."""
    for j, p in enumerate(syl):
        if is_vowel(p): return tuple(syl[j:])
    return tuple(syl)

def stress(word):
    """Nepali stress usually falls on the first syllable, but moves to the first
    heavy syllable (long vowel ā/e/o/ai/au, or closed syllable) if the first is light."""
    syl = syllables(phonemes(word))
    def heavy(s):
        r = rime(s)
        return r and (r[0].rstrip('~') in {'aa','e','o','ai','au'} or len(r) > 1)
    idx = 0  # Nepali stress is almost always on the first syllable
    parts = [roman_syl(s) for s in syl]
    parts[idx] = parts[idx].upper()
    return '-'.join(parts)

def roman_syl(s):
    return (''.join(s).replace('aa','ā').replace('~','̃').replace('ts','ch').replace('dz','j')
             .replace('T','ṭ').replace('D','ḍ').replace('R','ṛ'))
