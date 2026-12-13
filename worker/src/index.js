// Daily Nepali rhyme bot: a Cloudflare Worker that talks to Telegram.
// Every day at 12:05 Berlin time it sends 5 candidate words as buttons.
// Tapping one sends back that word's rhyme card from the pre-built bank.
import bank from '../../data/bank.json' with { type: 'json' };

const WORDS = Object.keys(bank);
const TZ = 'Europe/Berlin';
const SEND_HOUR = 12;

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

function card(w) {
  const c = bank[w];
  const groups = {
    perfect: '🎯 <b>First + last syllable rhyme</b> (same syllable count)',
    strong: '〰️ <b>Near rhymes</b> (last syllable rhymes, first is close)',
  };
  let out = `🎤 <b>${esc(w)}</b>  ·  ${esc(c.roman)}  ·  <i>${esc(c.english)}</i>\n` +
            `छन्द: <b>${esc(c.syl)}</b> · ${c.count} अक्षर · ${esc(c.pattern)} (${[...c.pattern].map(x => LG[x]).join('-')})\n` +
            `${esc(short(c.meaning, 110))}\n`;
  for (const kind of Object.keys(groups)) {
    const rs = c.rhymes.filter(r => r.type === kind);
    if (!rs.length) continue;
    out += `\n${groups[kind]}\n` + rs.map(r => `• <b>${esc(r.word)}</b>  ${esc(chh(r.syl, r.pattern))}: ${esc(short(r.meaning, 45))}`).join('\n') + '\n';
  }
  const en = c.rhymes.filter(r => r.type === 'english').map(r => r.word);
  if (en.length) out += `\n🇬🇧 <b>Nepali–English</b>\n${esc(en.join(', '))}\n`;
  out += `\n<i>। = लघु (short), ऽ = गुरु (long)</i>`;
  return out.slice(0, 4000);
}

async function handleUpdate(env, update) {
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
    } else if (text.startsWith('/history')) {
      const h = state.history.slice(-15).map(x => `${x.date}: ${x.word}`).join('\n') || 'No words yet.';
      await tg(env, 'sendMessage', { chat_id: chatId, text: h });
    } else if (bank[text]) {
      await tg(env, 'sendMessage', { chat_id: chatId, parse_mode: 'HTML', text: card(text) });
    } else {
      await tg(env, 'sendMessage', { chat_id: chatId, text: 'Commands: /today (5 words now), /more (5 different words), /history (past words).' });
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
        state.history.push({ date: new Date().toLocaleDateString('en-CA', { timeZone: TZ }), word: w });
        await tg(env, 'editMessageReplyMarkup', { chat_id: state.chatId, message_id: q.message.message_id, reply_markup: { inline_keyboard: [] } });
        await tg(env, 'sendMessage', { chat_id: state.chatId, parse_mode: 'HTML', text: card(w) });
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
      await handleUpdate(env, await request.json());
      return new Response('ok');
    }
    // One-time setup: open /setup?key=WEBHOOK_SECRET in a browser to connect Telegram to this Worker.
    if (url.pathname === '/setup' && url.searchParams.get('key') === env.WEBHOOK_SECRET) {
      const me = await tg(env, 'getMe', {});
      if (!me.ok) return Response.json({ ok: false, problem: 'Telegram rejected TELEGRAM_TOKEN. Copy the full token from @BotFather (looks like 123456789:ABC...) into the GitHub secret and run Deploy bot again.', token_shape: token(env).replace(/[A-Za-z0-9_-]/g, 'x') });
      const r = await tg(env, 'setWebhook', { url: `${url.origin}/telegram`, secret_token: env.WEBHOOK_SECRET, allowed_updates: ['message', 'callback_query'] });
      return Response.json({ bot: '@' + me.result.username, ...r });
    }
    return new Response(`Nepali rhyme bot: ${WORDS.length} words in the bank.`);
  },
  async scheduled(event, env) {
    // Two UTC triggers cover summer and winter time; only the one at 12:xx Berlin sends.
    const hour = Number(new Date(event.scheduledTime).toLocaleString('en-GB', { timeZone: TZ, hour: '2-digit', hour12: false }));
    if (hour !== SEND_HOUR) return;
    const state = await getState(env);
    if (!state.chatId) return;
    await sendChoices(env, state, '☀️ Word of the day: pick one');
    await putState(env, state);
  },
};
