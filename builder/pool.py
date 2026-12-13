"""Shortlist candidate 'word of the day' entries for manual curation."""
import gzip, json, re, sys
from phonetics import phonemes, syllables
d = json.load(gzip.open(sys.argv[1])); f = json.load(open(sys.argv[2]))
seen = set(); out = []
for e in d:
    w = e['word']
    if w in seen or not re.fullmatch(r'[ऀ-ॿ]+', w): continue
    seen.add(w)
    df = e['definitions'][0]; g = df.get('grammar', ''); et = df.get('etymology', '')
    if not any(g.startswith(x) for x in ['ना.', 'वि.', 'अक्रि.', 'सक्रि.']): continue
    senses = ' '.join(df.get('senses', []))
    if re.search(r'थर|जाति|गोत्र|ठाउँको नाम|प्रजाति|वनस्पति|रोग|औषधि|ग्रन्थ', senses): continue
    if not 2 <= len(syllables(phonemes(w))) <= 4: continue
    fr = f.get(w, 0)
    if 'सं.' in et and fr < 25: continue
    if 4 <= fr <= 150: out.append(w)
print(len(out), file=sys.stderr)
print(' '.join(out))
