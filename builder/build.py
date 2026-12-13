"""Build rhyme cards for Nepali words from the Nepali Brihat Sabdakosh dump."""
import gzip, json, math, re, sys
from phonetics import phonemes, roman, stress
from rhymes import score
from english import load_cmu, english_rhymes

def clean(s):
    s = re.sub(r'<span class="example">.*?</span>', '', s)
    s = re.sub(r'<[^>]+>', '', s)
    return s.strip(' ;।').split('।')[0][:90]

class Dict:
    def __init__(self, dump, freq, cmu, enfreq):
        self.entries = {}
        for e in json.load(gzip.open(dump)):
            w = e['word']
            if not re.fullmatch(r'[\u0900-\u097F]+', w) : continue
            self.entries.setdefault(w, []).extend(e['definitions'])
        self.freq = json.load(open(freq))
        self.ph = {w: phonemes(w) for w in self.entries}
        self.en = load_cmu(cmu, enfreq)

    def meaning(self, w, n=2):
        out = []
        for df in self.entries.get(w, []):
            for s in df.get('senses', []):
                m = re.sub(r'^[०-९]+\.\s*', '', clean(s))
                if m and m not in out: out.append(m)
        return ' / '.join(out[:n])

    def is_sanskrit(self, w):
        return any('सं.' in df.get('etymology', '') for df in self.entries.get(w, []))

    def card(self, w, n_ne=16, n_en=4):
        q = self.ph[w]
        found = []
        for o, p in self.ph.items():
            if w in o or o in w: continue           # skip compounds of the word itself
            kind, pts = score(q, p)
            if not kind: continue
            fr = self.freq.get(o, 0)
            if fr < 2 or fr > 3000: continue   # skip rare words and grammar words like वा, र
            m = self.meaning(o, 1)
            if not m or m.startswith('हे.') or re.search(r'नेपालको|जिल्ला|गाउँ.*नाम|को नाम$|नदी|हिमाल.*पर्ने', m): continue
            bonus = 12 * math.log10(1 + fr) - (6 if self.is_sanskrit(o) else 0) - 2 * max(0, len(p) - 8)
            found.append((pts + bonus, kind, o))
        found.sort(reverse=True)
        picked, per_kind = [], {}
        caps = {'exact': 10, 'slant': 6, 'assonance': 4}
        pass2 = []
        for s, kind, o in found:
            if per_kind.get(kind, 0) >= caps[kind]:
                pass2.append((s, kind, o)); continue
            # avoid near-duplicates sharing the same stem
            if any(o[:3] == x['word'][:3] and len(o) > 3 for x in picked): continue
            per_kind[kind] = per_kind.get(kind, 0) + 1
            picked.append({'word': o, 'type': kind, 'roman': roman(o), 'stress': stress(o), 'meaning': self.meaning(o)})
            if len(picked) >= n_ne: break
        for s, kind, o in pass2:                      # top up if a type ran short
            if len(picked) >= n_ne: break
            if any(o[:3] == x['word'][:3] and len(o) > 3 for x in picked): continue
            picked.append({'word': o, 'type': kind, 'roman': roman(o), 'stress': stress(o), 'meaning': self.meaning(o)})
        en = [{'word': e, 'type': 'english'} for e in english_rhymes(q, self.en, n_en)]
        return {'word': w, 'roman': roman(w), 'stress': stress(w), 'meaning': self.meaning(w),
                'rhymes': picked + en}

if __name__ == '__main__':
    D = Dict(*sys.argv[1:5])
    for w in sys.argv[5:]:
        print(json.dumps(D.card(w), ensure_ascii=False, indent=1))
