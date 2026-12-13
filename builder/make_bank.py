"""Build data/bank.json: one rhyme card per pool word."""
import json, sys, time
from build import Dict
D = Dict(*sys.argv[1:5])
pool = [l.strip().split('|') for l in open(sys.argv[5], encoding='utf-8') if l.strip()]
bank, missing = {}, []
t = time.time()
for w, en in pool:
    if w not in D.ph:
        missing.append(w); continue
    c = D.card(w); c['english'] = en
    bank[w] = c
json.dump(bank, open(sys.argv[6], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(bank), 'cards;', 'missing:', missing, round(time.time()-t), 's')
