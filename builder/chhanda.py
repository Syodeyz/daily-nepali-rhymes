"""Split Nepali words into syllables the way chhanda (Nepali prosody) counts them.

Each akshara with its vowel is one syllable: अबोला -> अ-बो-ला, बादल -> बा-द-ल.
A consonant with halanta (्) joins the syllable before it: सम्झना -> सम्-झ-ना.
Laghu (।) = short syllable; guru (ऽ) = long vowel, anusvara/visarga,
or a syllable followed by a conjunct or ending in a halanta consonant.
"""
VIRAMA = '्'
CONSONANTS = set('कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह')
INDEP_VOWELS = {'अ':'a','आ':'aa','इ':'i','ई':'ii','उ':'u','ऊ':'uu','ऋ':'ri','ए':'e','ऐ':'ai','ओ':'o','औ':'au'}
MATRAS = {'ा':'aa','ि':'i','ी':'ii','ु':'u','ू':'uu','ृ':'ri','े':'e','ै':'ai','ो':'o','ौ':'au'}
LONG = {'aa','ii','uu','e','ai','o','au'}
# sounds Nepali speakers don't separate
CONS_SOUND = {'श':'स','ष':'स','व':'ब','ण':'न','ञ':'न'}
VOWEL_SOUND = {'ii':'i','uu':'u','ri':'i'}

def aksharas(word):
    """Return a list of syllables: dict(text, onset[list], vowel, nasal, coda[list])."""
    w = word.replace('़', '')
    syl = []
    i, n = 0, len(w)
    pending = []           # consonants waiting for a vowel
    while i < n:
        ch = w[i]
        if ch in CONSONANTS:
            if i + 1 < n and w[i+1] == VIRAMA:
                pending.append(ch); i += 2; continue
            onset = pending + [ch]; pending = []
            i += 1
            v = 'a'
            if i < n and w[i] in MATRAS:
                v = MATRAS[w[i]]; i += 1
            syl.append({'onset': onset, 'vowel': v, 'nasal': '', 'coda': []})
        elif ch in INDEP_VOWELS:
            syl.append({'onset': pending, 'vowel': INDEP_VOWELS[ch], 'nasal': '', 'coda': []}); pending = []
            i += 1
        elif ch in 'ंँः' and syl:
            syl[-1]['nasal'] = ch; i += 1
        else:
            i += 1
    if pending:
        if syl: syl[-1]['coda'] += pending
        else: syl.append({'onset': pending, 'vowel': '', 'nasal': '', 'coda': []})
    # a halanta cluster before a consonant: first consonant closes the previous syllable
    for k in range(1, len(syl)):
        if len(syl[k]['onset']) >= 2 and syl[k-1]['vowel']:
            syl[k-1]['coda'].append(syl[k]['onset'].pop(0))
    return syl

def text(s):
    t = ''
    for c in s['onset']: t += c + VIRAMA
    t = t[:-1] if t.endswith(VIRAMA) else t
    return t

def is_guru(s):
    return s['vowel'] in LONG or s['nasal'] in ('ं', 'ः') or bool(s['coda'])

def split(word):
    """Return syllables as written text, e.g. ['अ', 'बो', 'ला'], by cutting the word at akshara boundaries."""
    w = word.replace('़', '')
    parts, cur, i, n = [], '', 0, len(w)
    while i < n:
        ch = w[i]
        starts_new = (ch in CONSONANTS or ch in INDEP_VOWELS) and cur and not cur.endswith(VIRAMA)
        if starts_new:
            parts.append(cur); cur = ''
        cur += ch; i += 1
    if cur: parts.append(cur)
    # move a leading halanta consonant onto the previous syllable (सम्झना: स|म्झ|ना -> सम्|झ|ना)
    out = []
    for p in parts:
        if out and len(p) > 2 and p[1] == VIRAMA and p[0] in CONSONANTS and not out[-1].endswith(VIRAMA):
            out[-1] += p[:2]; p = p[2:]
        out.append(p)
    return out

def pattern(word):
    return ''.join('ऽ' if is_guru(s) else '।' for s in aksharas(word))

def sound(s):
    """What a syllable sounds like: (onset sound, vowel sound, coda sound)."""
    on = ''.join(CONS_SOUND.get(c, c) for c in s['onset'])
    v = VOWEL_SOUND.get(s['vowel'], s['vowel'])
    co = ''.join(CONS_SOUND.get(c, c) for c in s['coda'])
    return on, v, co

def describe(word):
    return {'syllables': split(word), 'count': len(aksharas(word)), 'pattern': pattern(word)}
