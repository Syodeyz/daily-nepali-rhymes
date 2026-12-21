"""Build rhyme cards for Nepali words from the Nepali Brihat Sabdakosh dump."""
import gzip, json, math, re, sys
from phonetics import phonemes, roman, stress
from rhymes2 import score, Word
from chhanda import split, pattern
from english import load_cmu, english_rhymes

def clean(s):
    s = re.sub(r'<span class="example">.*?</span>', '', s)
    s = re.sub(r'<[^>]+>', '', s)
    return s.strip(' ;।').split('।')[0][:220]

class Dict:
    def __init__(self, dump, freq, cmu, enfreq):
        self.entries = {}
        for e in json.load(gzip.open(dump)):
            w = e['word']
            if not re.fullmatch(r'[\u0900-\u097F]+', w) : continue
            self.entries.setdefault(w, []).extend(e['definitions'])
        self.freq = json.load(open(freq))
        self.ph = {w: phonemes(w) for w in self.entries}
        self.wd = {w: Word(w) for w in self.entries}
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

    def syl(self, w):
        return '-'.join(split(w))

    def card(self, w, n_ne=16, n_en=4, max_freq=100):
        q = self.wd[w]
        found = []
        for o, c in self.wd.items():
            if o == w or w in o or o in w: continue
            kind, pts = score(q, c)
            if not kind: continue
            fr = self.freq.get(o, 0)
            if fr < 2 or fr > max_freq: continue        # skip rare words and very common ones
            m = self.meaning(o, 1)
            if not m or m.startswith('हे.') or re.search(r'नेपालको|जिल्ला|गाउँ.*नाम|को नाम$|नदी|हिमाल.*पर्ने', m): continue
            bonus = 14 * math.log10(1 + fr) - (5 if self.is_sanskrit(o) else 0)
            found.append((pts + bonus, kind, o))
        found.sort(reverse=True)
        picked = []
        for s, kind, o in found:
            if any(o[:2] == x['word'][:2] and o[-2:] == x['word'][-2:] for x in picked): continue  # near-duplicates
            picked.append({'word': o, 'type': kind, 'syl': self.syl(o), 'pattern': pattern(o), 'meaning': self.meaning(o)})
            if len(picked) >= n_ne: break
        en = [{'word': e, 'type': 'english'} for e in english_rhymes(self.ph[w], self.en, n_en)]
        return {'word': w, 'roman': roman(w), 'syl': self.syl(w), 'count': len(q.syl), 'pattern': q.pat,
                'meaning': self.meaning(w), 'rhymes': picked + en}

if __name__ == '__main__':
    D = Dict(*sys.argv[1:5])
    for w in sys.argv[5:]:
        print(json.dumps(D.card(w), ensure_ascii=False, indent=1))
