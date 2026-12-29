# Daily Nepali Rhymes

A private Telegram bot for rap and poetry practice. Every day at **12:05 (Berlin time)** it sends
5 Nepali words as buttons. Tap one and it replies with about 20 rhymes for it:

- 🎯 **Exact rhymes**: same ending sound (बादल → मादल, चामल, पागल)
- 〰️ **Slant rhymes**: close-sounding endings (बादल → बाँदर, जनावर)
- 🎵 **Vowel rhymes**: same vowel pattern
- 🇬🇧 **Nepali–English**: English words that sound alike (कोपिलो → pillow, willow)

Each word and rhyme shows its full dictionary meaning and its chhanda breakdown (अ-बो-ला · ।ऽऽ).
After you pick a word, tap ⭐ on the rhymes you'd actually use. Your picks and starred rhymes are saved for good in Cloudflare KV.

## How it works

Everything is pre-computed, so no AI or paid API runs at bot time.

- `data/pool.txt`: 443 hand-picked everyday, poetic words, each with a short English meaning. Add your own lines as `शब्द|meaning`.
- `builder/`: Python scripts that read the Nepal Academy *Brihat Shabdakosh* (123k words, from
  [this JSON dump](https://github.com/bikashpadhikari/nepali-brihat-sabdakosh-json)), work out pronunciation,
  and find rhymes. English rhymes use the CMU Pronouncing Dictionary.
  - `phonetics.py`: Devanagari → pronunciation, syllables, stress
  - `chhanda.py`: splits words into chhanda syllables (अ-बो-ला) with laghu/guru (।ऽ)
  - `rhymes2.py`: rhyme scoring, where the first and last syllables must rhyme
  - `english.py`: Nepali–English sound matching
  - `make_bank.py`: builds `data/bank.json`, one rhyme card per pool word
- `data/freq.json`: how often each word appears in the dictionary's own definitions. It's used to prefer words people actually use.
- `worker/`: the Cloudflare Worker (free plan) that runs the bot and the daily schedule. It remembers used words in KV so you never get the same word twice.

## Bot commands

- `/today`: 5 words right now
- `/more`: 5 different words
- `/collection`: every word you've picked, by date, with the rhymes you starred
- `/week`: the week so far, from Sunday to today. The full Sunday–Saturday digest arrives automatically every **Sunday at 10:05 Berlin time**
- `/web`: a private link to the same collection as a web page (`/collection.json` gives the raw data)
- Send any word from the pool, such as `सपना`, to see its rhyme card again.

## One-time setup

1. Create a bot with **@BotFather** in Telegram (`/newbot`) and copy the token.
2. In Cloudflare, create an API token with the **Edit Cloudflare Workers** template, and copy your Account ID.
3. In this repo, open **Settings → Secrets and variables → Actions** and add these secrets:
   - `TELEGRAM_TOKEN`: the BotFather token
   - `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`
   - `WEBHOOK_SECRET`: any long random string you make up (letters and digits only)
4. Run the **Deploy bot** workflow (Actions tab). It runs on every push to `main` too.
5. Open `https://nepali-rhyme-bot.<your-subdomain>.workers.dev/setup?key=<WEBHOOK_SECRET>` once.
   It should show `"ok":true`.
6. Send `/start` to your bot. The first chat that does this becomes the owner, and everyone else is ignored.

## Refilling or changing the word bank

```bash
# download sources
git clone --depth 1 https://github.com/bikashpadhikari/nepali-brihat-sabdakosh-json /tmp/sk
git clone --depth 1 https://github.com/cmusphinx/cmudict /tmp/cmu
curl -sLo /tmp/en_50k.txt https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/en/en_50k.txt
# rebuild (about 3 minutes)
python3 builder/make_bank.py /tmp/sk/sabdakosh.json.gz data/freq.json /tmp/cmu/cmudict.dict /tmp/en_50k.txt data/pool.txt data/bank.json
```

Commit and push, and the bot redeploys itself.

Note: the dictionary content comes from the Nepal Academy's dictionary via an unofficial dump with no stated licence, so keep this repo private.
