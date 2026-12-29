// /start, /settings, /add, /stats, /help (app/handlers/start.py, add.py, misc.py).
import { T, fmt } from './texts.js';
import * as K from './kb.js';
import * as S from './store.js';
import { localNow } from './dates.js';
import { progress, bar } from './progress.js';
import { escapeHtml as e, reply, edit, removeKeyboard } from './send.js';

const TIME_RE = /^([01]?\d|2[0-3])[:.]([0-5]\d)$/;
const WORD_RE = /^[A-Za-z][A-Za-z '\-]{0,49}$/;

export function parseTime(text) {
  const m = TIME_RE.exec(String(text || '').trim());
  return m ? `${String(Number(m[1])).padStart(2, '0')}:${m[2]}` : null;
}

export function normalizeWord(text) {
  const w = String(text || '').split(/\s+/).filter(Boolean).join(' ');
  return WORD_RE.test(w) ? w.toLowerCase() : null;
}

// ---------- suhbat holati ----------
export async function setState(userId, fsm, data = null) {
  await S.updateUser(userId, { fsm, fsm_data: data ? JSON.stringify(data) : null });
}
export const clearState = (userId) => setState(userId, null);
export const stateData = (user) => (user && user.fsm_data ? JSON.parse(user.fsm_data) : {});

// ---------- sozlash ----------
const settingsText = (u) => fmt(T.SETTINGS, { level: u.level, count: u.daily_new, time: u.remind_time });

/** Eslatma vaqti. Vaqt bugun allaqachon o'tgan bo'lsa, bugungi eslatma darhol kelmasin. */
export function timeFields(user, value) {
  const fields = { remind_time: value };
  const now = localNow(user.tz);
  if (now.hm >= value) fields.last_morning_sent = now.day;
  return fields;
}

async function sendHint(userId) {
  const app = await K.openApp();
  if (app) await reply(userId, T.WEBAPP_HINT, app);
}

async function finishTime(userId, mode) {
  const user = await S.getUser(userId);
  if (mode === 'ob') {
    await S.updateUser(userId, { onboarded: 1 });
    await reply(userId, T.MENU_HINT, K.mainMenu());
    await reply(userId, fmt(T.ONBOARD_DONE, { level: user.level, count: user.daily_new, time: user.remind_time }), K.startToday());
    await sendHint(userId);
  } else {
    await reply(userId, T.SAVED + '\n\n' + settingsText(user), K.settingsMenu());
  }
}

export async function cmdStart(user) {
  await clearState(user.user_id);
  if (user.onboarded) {
    await reply(user.user_id, T.WELCOME_BACK, K.mainMenu());
    await sendHint(user.user_id);
    return;
  }
  await reply(user.user_id, T.WELCOME);
  await reply(user.user_id, T.ASK_LEVEL, K.levels('ob'));
}

export async function cmdSettings(user) {
  await clearState(user.user_id);
  if (!user.onboarded) { await reply(user.user_id, T.NEED_START); return; }
  await reply(user.user_id, settingsText(user), K.settingsMenu());
}

export async function cbSettingsMenu(cb, what) {
  if (what === 'level') await edit(cb.message, T.ASK_LEVEL, K.levels('st'));
  else if (what === 'count') await edit(cb.message, T.ASK_COUNT, K.counts('st'));
  else if (what === 'time') await edit(cb.message, T.ASK_TIME, K.times('st'));
}

export async function cbConfig(cb, mode, field, value) {
  const uid = cb.from.id;
  await removeKeyboard(cb.message);
  if (field === 'level' && S.LEVELS.includes(value)) {
    await S.updateUser(uid, { level: value });
    if (mode === 'ob') {
      await edit(cb.message, `${T.ASK_LEVEL} <b>${value}</b>`);
      await reply(uid, T.ASK_COUNT, K.counts('ob'));
    } else await finishTime(uid, mode);
  } else if (field === 'count' && K.COUNTS.includes(Number(value))) {
    await S.updateUser(uid, { daily_new: Number(value) });
    if (mode === 'ob') {
      await edit(cb.message, `${T.ASK_COUNT} <b>${value} ta</b>`);
      await reply(uid, T.ASK_TIME, K.times('ob'));
    } else await finishTime(uid, mode);
  } else if (field === 'time') {
    if (value === 'custom') {
      await setState(uid, 'time', { mode });
      await reply(uid, T.ASK_TIME_CUSTOM);
      return;
    }
    const t = parseTime(value);
    if (t) {
      await S.updateUser(uid, timeFields(await S.getUser(uid), t));
      if (mode === 'ob') await edit(cb.message, `${T.ASK_TIME} <b>${t}</b>`);
      await finishTime(uid, mode);
    }
  }
}

export async function onTimeText(user, text) {
  const t = parseTime(text);
  if (!t) { await reply(user.user_id, T.BAD_TIME); return; }
  const mode = stateData(user).mode || 'st';
  await clearState(user.user_id);
  await S.updateUser(user.user_id, timeFields(user, t));
  await finishTime(user.user_id, mode);
}

// ---------- /add ----------
export async function cmdAdd(user) {
  if (!user.onboarded) { await reply(user.user_id, T.NEED_START); return; }
  await setState(user.user_id, 'add_word');
  await reply(user.user_id, T.ADD_ASK_WORD);
}

export async function onAddWord(user, text) {
  const uid = user.user_id;
  const word = normalizeWord(text);
  if (!word) { await reply(uid, T.ADD_BAD_WORD); return; }
  if (await S.findWord(word, uid)) {
    await clearState(uid);
    await reply(uid, fmt(T.ADD_EXISTS_OWN, { word: e(word) }));
    return;
  }
  const glob = await S.findWord(word, S.GLOBAL_OWNER);
  if (glob) {
    await clearState(uid);
    if (await S.hasUserWord(uid, glob.id)) await reply(uid, fmt(T.ADD_EXISTS_LEARNING, { word: e(word) }));
    else {
      await S.learn(uid, glob.id, S.userToday(user));
      await reply(uid, fmt(T.ADD_FROM_DICT, { word: e(word), translation: e(glob.translation_uz) }));
    }
    return;
  }
  await setState(uid, 'add_translation', { word });
  await reply(uid, fmt(T.ADD_ASK_TRANSLATION, { word: e(word) }));
}

export async function onAddTranslation(user, text) {
  const tr = String(text).split(/\s+/).filter(Boolean).join(' ');
  if (tr.length < 1 || tr.length > 100) { await reply(user.user_id, T.ADD_BAD_TRANSLATION); return; }
  await setState(user.user_id, 'add_example', { ...stateData(user), translation: tr });
  await reply(user.user_id, T.ADD_ASK_EXAMPLE, K.skip());
}

export async function saveAdded(user, example) {
  const uid = user.user_id;
  const data = stateData(user);
  await clearState(uid);
  if (!data.word || !data.translation) return T.CANCELLED;
  if (await S.findWord(data.word, uid)) return fmt(T.ADD_EXISTS_OWN, { word: e(data.word) });
  const wid = await S.addCustomWord(uid, data.word, data.translation, example);
  await S.learn(uid, wid, S.userToday(user));
  return fmt(T.ADD_DONE, { word: e(data.word), translation: e(data.translation) });
}

// ---------- /stats, /help ----------
export async function progressText(uid, day, level) {
  const p = await progress(uid, day, 7);
  const lv = p.levels.find((x) => x.level === level);
  if (!lv) return '';
  const tw = p.this_week, lw = p.last_week;
  const nowN = tw.learned + tw.reviewed, prevN = lw.learned + lw.reviewed;
  const trend = nowN > prevN ? T.TREND_UP : nowN < prevN ? T.TREND_DOWN : '';
  let text = fmt(T.PROGRESS, {
    level, bar: bar(lv.seen, lv.total), pct: lv.total ? Math.round((lv.seen * 100) / lv.total) : 0,
    seen: lv.seen, total: lv.total, w_learned: tw.learned, w_reviewed: tw.reviewed, trend,
    best: p.best_streak, active: p.active_days,
  });
  if (p.accuracy !== null) text += fmt(T.PROGRESS_ACC, { acc: p.accuracy });
  const nxt = p.achievements.find((a) => !a.done);
  if (nxt) text += fmt(T.PROGRESS_NEXT, nxt);
  return text;
}

export async function cmdStats(user) {
  if (!user.onboarded) { await reply(user.user_id, T.NEED_START); return; }
  const uid = user.user_id;
  const day = S.userToday(user);
  const s = await S.stats(uid, day);
  await reply(uid, fmt(T.STATS, s) + await progressText(uid, day, s.level), await K.openApp());
}

export async function cmdHelp(user) {
  await reply(user.user_id, T.HELP, user.onboarded ? K.mainMenu() : null);
  await sendHint(user.user_id);
}
