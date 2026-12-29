// Daily Nepali rhyme bot: a Cloudflare Worker that talks to Telegram.
// Every day at 12:05 Berlin time it sends 5 candidate words as buttons.
// Tapping one sends back that word's rhyme card from the pre-built bank.
import bank from '../../data/bank.json' with { type: 'json' };

const WORDS = Object.keys(bank);
const TZ = 'Europe/Berlin';
const SEND_HOUR = 12;
const DIGEST_HOUR = 10; // Sunday weekly digest at 10:05, Berlin time

// Tolerate a token pasted with spaces, quotes or a leading "bot".
const token = env => String(env.TELEGRAM_TOKEN || '').trim().replace(/^["']|["']$/g, '').replace(/^bot/i, '');

async function tg(env, method, body) {
  const r = await fetch(`https://api.telegram.org/bot${token(env)}/${method}`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(body),
  });
  return r.json();
}

async function getState(env) {
  return (await env.STATE.get('state', 'json')) || { chatId: null, used: [], offered: [], history: [] };
}
const putState = (env, s) => env.STATE.put('state', JSON.stringify(s));

function pickFive(state) {
  const used = new Set(state.used);
  let free = WORDS.filter(w => !used.has(w));
  if (free.length < 5) { state.used = []; free = WORDS.slice(); }
  for (let i = free.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [free[i], free[j]] = [free[j], free[i]];
  }
  return free.slice(0, 5);
}

const esc = s => String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const short = (s, n = 55) => (s && s.length > n ? s.slice(0, n - 1) + '…' : s || '');

async function sendChoices(env, state, intro) {
  const five = pickFive(state);
  state.offered = five;
  const lines = five.map((w, i) => `${i + 1}. <b>${esc(w)}</b>  ${esc(bank[w].syl)} · ${esc(bank[w].pattern)} · ${esc(bank[w].english)}`);
  const keyboard = five.map(w => [{ text: `${w} · ${bank[w].english}`, callback_data: `pick:${WORDS.indexOf(w)}` }]);
  keyboard.push([{ text: '🔄 Show 5 different words', callback_data: 'more' }]);
  await tg(env, 'sendMessage', {
    chat_id: state.chatId,
    parse_mode: 'HTML',
    text: `${intro}\n\n${lines.join('\n')}\n\nTap the word you want to rhyme today.`,
    reply_markup: { inline_keyboard: keyboard },
  });
}

const LG = { '।': 'लघु', 'ऽ': 'गुरु' };
const chh = (syl, pat) => `${syl}  ${pat}`;

// Returns one or more messages (Telegram allows 4096 characters each), with full meanings.
function card(w) {
  const c = bank[w];
  const groups = {
    perfect: '🎯 <b>First + last syllable rhyme</b> (same syllable count)',
    strong: '〰️ <b>Near rhymes</b> (last syllable rhymes, first is close)',
  };
  const blocks = [`🎤 <b>${esc(w)}</b>  ·  ${esc(c.roman)}  ·  <i>${esc(c.english)}</i>\n` +
    `छन्द: <b>${esc(c.syl)}</b> · ${c.count} अक्षर · ${esc(c.pattern)} (${[...c.pattern].map(x => LG[x]).join('-')})\n` +
    `📖 ${esc(c.meaning)}`];
  for (const kind of Object.keys(groups)) {
    const rs = c.rhymes.filter(r => r.type === kind);
    if (!rs.length) continue;
    blocks.push(groups[kind]);
    for (const r of rs) blocks.push(`• <b>${esc(r.word)}</b>  ${esc(chh(r.syl, r.pattern))}\n   ${esc(r.meaning)}`);
  }
  const en = c.rhymes.filter(r => r.type === 'english').map(r => r.word);
  if (en.length) blocks.push(`🇬🇧 <b>Nepali–English</b>\n${esc(en.join(', '))}`);
  blocks.push(`<i>। = लघु (short), ऽ = गुरु (long)</i>`);
  const msgs = []; let cur = '';
  for (const b of blocks) {
    const sep = b.startsWith('•') ? '\n' : '\n\n';
    if (cur && (cur + sep + b).length > 3900) { msgs.push(cur); cur = b; continue; }
    cur = cur ? cur + sep + b : b;
  }
  if (cur) msgs.push(cur);
  return msgs;
}

const sendCard = async (env, chatId, w) => {
  for (const t of card(w)) await tg(env, 'sendMessage', { chat_id: chatId, parse_mode: 'HTML', text: t });
};

// ⭐ picker: one button per rhyme; tapping toggles it into today's collection entry.
function starKeyboard(w, picks) {
  const c = bank[w], wi = WORDS.indexOf(w);
  const btns = c.rhymes.map((r, i) => ({ text: (picks.includes(r.word) ? '⭐ ' : '') + r.word, callback_data: `s:${wi}:${i}` }));
  const rows = [];
  for (let i = 0; i < btns.length; i += 3) rows.push(btns.slice(i, i + 3));
  return { inline_keyboard: rows };
}

function entryFor(state, w) {
  // the most recent pick of this word holds its starred rhymes
  for (let i = state.history.length - 1; i >= 0; i--) if (state.history[i].word === w) return state.history[i];
  return null;
}

function collectionText(state) {
  if (!state.history.length) return ['Your collection is empty. Pick a word first.'];
  const blocks = state.history.map(h => {
    const c = bank[h.word];
    const picks = (h.picks || []).length ? (h.picks || []).join(', ') : '(no ⭐ yet)';
    return `<b>${esc(h.date)}</b> · <b>${esc(h.word)}</b> ${esc(c ? c.syl + ' ' + c.pattern : '')}\n⭐ ${esc(picks)}`;
  });
  const msgs = []; let cur = '📚 <b>Your collection</b>\n';
  for (const b of blocks) {
    if ((cur + '\n\n' + b).length > 3800) { msgs.push(cur); cur = ''; }
    cur += (cur ? '\n\n' : '') + b;
  }
  msgs.push(cur);
  return msgs;
}

function collectionPage(state) {
  const rows = state.history.slice().reverse().map(h => {
    const c = bank[h.word] || {};
    const picks = (h.picks || []).map(p => {
      const r = (c.rhymes || []).find(x => x.word === p) || {};
      return `<li><b>${esc(p)}</b> ${esc(r.syl || '')} <span class="p">${esc(r.pattern || '')}</span> <span class="m">${esc(r.meaning || "")}</span></li>`;
    }).join('');
    return `<section><h2>${esc(h.word)} <small>${esc(c.syl || '')} · ${esc(c.pattern || '')} · ${esc(c.english || '')}</small></h2>
      <div class="d">${esc(h.date)}</div>${picks ? `<ul>${picks}</ul>` : '<p class="m">No ⭐ rhymes picked.</p>'}</section>`;
  }).join('');
  return `<!DOCTYPE html><html lang="ne"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>मेरो शब्द सङ्ग्रह</title><style>
body{font:16px/1.5 system-ui,sans-serif;max-width:720px;margin:0 auto;padding:16px;background:#faf8f5;color:#222}
h1{font-size:22px}section{background:#fff;border:1px solid #e6e1da;border-radius:10px;padding:12px 16px;margin:12px 0}
h2{margin:0;font-size:20px}small{font-weight:400;color:#666;font-size:14px}.d{color:#888;font-size:13px}
ul{padding-left:18px;margin:8px 0 0}.p{color:#a05a00}.m{color:#666;font-size:14px}
</style></head><body><h1>📚 मेरो शब्द सङ्ग्रह · ${state.history.length} words</h1>${rows || '<p>Nothing yet.</p>'}</body></html>`;
}

// ── Weekly digest ──────────────────────────────────────────────
const berlinDate = t => new Date(t).toLocaleDateString('en-CA', { timeZone: TZ });            // 2026-12-28
const niceDate = d => new Date(d + 'T12:00:00Z').toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' });

// Weeks run Sunday to Saturday, so every pick lands in exactly one digest:
// the Sunday 10:05 digest covers the previous Sunday through yesterday (Saturday),
// and a word picked on Sunday counts toward the next one.
// /week on demand shows the week in progress: the latest Sunday through today.
function weekEntries(state, now, scheduled) {
  const dow = new Date(berlinDate(now) + 'T12:00:00Z').getUTCDay(); // 0 = Sunday
  const back = scheduled ? 7 : dow;
  const from = berlinDate(now - back * 864e5);
  const today = berlinDate(scheduled ? now - 864e5 : now);
  return { from, today, entries: state.history.filter(h => h.date >= from && h.date <= today) };
}

function digest(state, now, scheduled = false) {
  const { from, today, entries } = weekEntries(state, now, scheduled);
  const head = `📅 <b>Your rhyme week</b>  ·  ${niceDate(from)} – ${niceDate(today)}\n━━━━━━━━━━━━━━━━━━`;
  if (!entries.length) return [`${head}\n\nNo words picked this week. Send /today to pick one now.`];
  let stars = 0;
  const blocks = entries.map((h, i) => {
    const c = bank[h.word];
    if (!c) return `<b>${i + 1}. ${esc(h.word)}</b>`;
    const picks = (h.picks || []).map(p => c.rhymes.find(r => r.word === p)).filter(Boolean);
    stars += picks.length;
    let b = `<b>${i + 1}. ${esc(h.word)}</b>  ·  <i>${esc(c.english)}</i>\n` +
            `     ${niceDate(h.date)}  ·  छन्द <b>${esc(c.syl)}</b>  ${esc(c.pattern)}  (${c.count} अक्षर)\n`;
    if (picks.length) {
      b += picks.map(r => r.type === 'english'
        ? `     ⭐ ${esc(r.word)}  <i>(English)</i>`
        : `     ⭐ <b>${esc(r.word)}</b>  ${esc(r.syl)}  ${esc(r.pattern)}`).join('\n');
    } else {
      const top = c.rhymes.filter(r => r.type === 'perfect').slice(0, 3);
      b += `     <i>No ⭐ yet. Best matches:</i>\n` + top.map(r => `     ▫️ ${esc(r.word)}  ${esc(r.syl)}  ${esc(r.pattern)}`).join('\n');
    }
    return b;
  });
  const foot = `━━━━━━━━━━━━━━━━━━\n🧾 ${entries.length} word${entries.length > 1 ? 's' : ''} · ${stars} ⭐ rhyme${stars === 1 ? '' : 's'} this week\n` +
               `<i>। = लघु · ऽ = गुरु · type a word to edit its ⭐ · /collection for everything</i>`;
  const msgs = []; let cur = head;
  for (const b of [...blocks, foot]) {
    if ((cur + '\n\n' + b).length > 3900) { msgs.push(cur); cur = b; } else cur += '\n\n' + b;
  }
  msgs.push(cur);
  return msgs;
}

const sendDigest = async (env, state, now, scheduled = false) => {
  for (const t of digest(state, now, scheduled)) await tg(env, 'sendMessage', { chat_id: state.chatId, parse_mode: 'HTML', text: t });
};

async function handleUpdate(env, update, origin = "") {
  const state = await getState(env);
  if (update.message) {
    const chatId = update.message.chat.id;
    const text = (update.message.text || '').trim();
    if (!state.chatId) { state.chatId = chatId; }
    if (chatId !== state.chatId) return; // private bot: ignore everyone else
    if (text.startsWith('/start')) {
      await putState(env, state);
      await sendChoices(env, state, '👋 Hi! Every day at 12:05 you get 5 words. Here are your first ones:');
    } else if (text.startsWith('/more') || text.startsWith('/today')) {
      await sendChoices(env, state, '🎲 Here are 5 words:');
    } else if (text.startsWith('/history') || text.startsWith('/collection')) {
      for (const t of collectionText(state)) await tg(env, 'sendMessage', { chat_id: chatId, parse_mode: 'HTML', text: t });
    } else if (text.startsWith('/week')) {
      await sendDigest(env, state, Date.now());
    } else if (text.startsWith('/web')) {
      await tg(env, 'sendMessage', { chat_id: chatId, text: `Your collection page (keep this link private):\n${origin}/collection?key=${env.WEBHOOK_SECRET}` });
    } else if (bank[text]) {
      await sendCard(env, chatId, text);
      const e = entryFor(state, text);
      if (e) await tg(env, 'sendMessage', { chat_id: chatId, text: '⭐ Tap the rhymes you like:', reply_markup: starKeyboard(text, e.picks || []) });
    } else {
      await tg(env, 'sendMessage', { chat_id: chatId, text: 'Commands: /today (5 words now), /more (5 different words), /collection (your words and ⭐ rhymes), /week (this week’s digest), /web (link to your collection page).' });
    }
    await putState(env, state);
    return;
  }
  const q = update.callback_query;
  if (q && q.message && q.message.chat.id === state.chatId) {
    await tg(env, 'answerCallbackQuery', { callback_query_id: q.id });
    if (q.data === 'more') {
      await sendChoices(env, state, '🎲 5 different words:');
    } else if (q.data.startsWith('pick:')) {
      const w = WORDS[Number(q.data.slice(5))];
      if (w) {
        if (!state.used.includes(w)) state.used.push(w);
        if (!entryFor(state, w)) state.history.push({ date: new Date().toLocaleDateString('en-CA', { timeZone: TZ }), word: w, picks: [] });
        await tg(env, 'editMessageReplyMarkup', { chat_id: state.chatId, message_id: q.message.message_id, reply_markup: { inline_keyboard: [] } });
        await sendCard(env, state.chatId, w);
        await tg(env, 'sendMessage', { chat_id: state.chatId, text: '⭐ Tap the rhymes you would actually use. They are saved to your collection (/collection).', reply_markup: starKeyboard(w, []) });
      }
    } else if (q.data.startsWith('s:')) {
      const [, wi, ri] = q.data.split(':').map(Number);
      const w = WORDS[wi], r = w && bank[w].rhymes[ri];
      const e = w && entryFor(state, w);
      if (r && e) {
        e.picks = e.picks || [];
        const k = e.picks.indexOf(r.word);
        if (k >= 0) e.picks.splice(k, 1); else e.picks.push(r.word);
        await tg(env, 'editMessageReplyMarkup', { chat_id: state.chatId, message_id: q.message.message_id, reply_markup: starKeyboard(w, e.picks) });
      }
    }
    await putState(env, state);
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === 'POST' && url.pathname === '/telegram') {
      if (request.headers.get('X-Telegram-Bot-Api-Secret-Token') !== env.WEBHOOK_SECRET) return new Response('no', { status: 403 });
      await handleUpdate(env, await request.json(), url.origin);
      return new Response('ok');
    }
    // One-time setup: open /setup?key=WEBHOOK_SECRET in a browser to connect Telegram to this Worker.
    if (url.pathname === '/setup' && url.searchParams.get('key') === env.WEBHOOK_SECRET) {
      const me = await tg(env, 'getMe', {});
      if (!me.ok) return Response.json({ ok: false, problem: 'Telegram rejected TELEGRAM_TOKEN. Copy the full token from @BotFather (looks like 123456789:ABC...) into the GitHub secret and run Deploy bot again.', token_shape: token(env).replace(/[A-Za-z0-9_-]/g, 'x') });
      const r = await tg(env, 'setWebhook', { url: `${url.origin}/telegram`, secret_token: env.WEBHOOK_SECRET, allowed_updates: ['message', 'callback_query'] });
      return Response.json({ bot: '@' + me.result.username, ...r });
    }
    if (url.pathname.startsWith('/collection') && url.searchParams.get('key') === env.WEBHOOK_SECRET) {
      const state = await getState(env);
      if (url.pathname === '/collection.json') return Response.json(state.history);
      return new Response(collectionPage(state), { headers: { 'content-type': 'text/html; charset=utf-8' } });
    }
    return new Response(`Nepali rhyme bot: ${WORDS.length} words in the bank.`);
  },
  async scheduled(event, env) {
    // Runs every hour at :05 UTC; acts only at the right Berlin hour, so summer/winter time just works.
    const t = event.scheduledTime;
    const hour = Number(new Date(t).toLocaleString('en-GB', { timeZone: TZ, hour: '2-digit', hour12: false }));
    const weekday = new Date(t).toLocaleDateString('en-GB', { timeZone: TZ, weekday: 'short' });
    const state = await getState(env);
    if (!state.chatId) return;
    if (hour === SEND_HOUR) {
      await sendChoices(env, state, '☀️ Word of the day: pick one');
      await putState(env, state);
    } else if (hour === DIGEST_HOUR && weekday === 'Sun') {
      await sendDigest(env, state, t, true);
    }
  },
};
