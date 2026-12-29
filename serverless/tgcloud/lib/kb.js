// Klaviaturalar (app/keyboards.py bilan bir xil).
import { cache, kv } from 'sdk';
import { T, fmt } from './texts.js';
import { LEVELS } from './store.js';

export const COUNTS = [5, 10, 15];
export const TIMES = ['07:00', '08:00', '09:00', '10:00', '12:00', '18:00', '19:00', '21:00'];

const B = (text, data) => ({ text, callback_data: data });
const kb = (rows) => ({ inline_keyboard: rows });

// mode: "ob" - birinchi sozlash, "st" - /settings
export const levels = (mode) => kb([LEVELS.map((lv) => B(lv, `cfg:${mode}:level:${lv}`))]);

export const counts = (mode) =>
  kb([COUNTS.map((n) => B(`${n} ta` + (n === 10 ? ' ⭐' : ''), `cfg:${mode}:count:${n}`))]);

export function times(mode) {
  const rows = [];
  for (let i = 0; i < TIMES.length; i += 4) {
    rows.push(TIMES.slice(i, i + 4).map((t) => B(t + (t === '09:00' ? ' ⭐' : ''), `cfg:${mode}:time:${t}`)));
  }
  rows.push([B(T.BTN_CUSTOM_TIME, `cfg:${mode}:time:custom`)]);
  return kb(rows);
}

export const settingsMenu = () => kb([
  [B(T.BTN_LEVEL, 'set:level')], [B(T.BTN_COUNT, 'set:count')], [B(T.BTN_TIME, 'set:time')],
]);
export const startToday = () => kb([[B(T.BTN_START, 'go:today')]]);
export const extraNew = () => kb([[B(T.BTN_EXTRA, 'go:extra')]]);
export const levelUp = (next) => kb([[B(fmt(T.BTN_LEVEL_UP, { level: next }), `lvl:${next}`)]]);
export const cardNew = (sid, idx) => kb([[B(T.BTN_LEARNED, `c:${sid}:${idx}:l`)]]);
export const cardHidden = (sid, idx) => kb([[B(T.BTN_SHOW, `c:${sid}:${idx}:r`)]]);
export const cardRevealed = (sid, idx) => kb([[B(T.BTN_KNOW, `c:${sid}:${idx}:y`), B(T.BTN_DONT, `c:${sid}:${idx}:n`)]]);
export const skip = () => kb([[B(T.BTN_SKIP, 'add:skip')]]);
export const continueToday = () => kb([[B(T.BTN_CONTINUE, 'go:today')]]);

export function merge(...markups) {
  const rows = [];
  for (const m of markups) if (m) rows.push(...m.inline_keyboard);
  return kb(rows);
}

/** Pastda doim turadigan asosiy menyu. */
export const mainMenu = () => ({
  keyboard: [
    [{ text: T.MENU_START }],
    [{ text: T.MENU_STATS }, { text: T.MENU_ADD }],
    [{ text: T.MENU_SETTINGS }, { text: T.MENU_HELP }],
  ],
  resize_keyboard: true,
  is_persistent: true,
});

/** Mini App manzili (tasks/setup yozib qo'yadi). */
export async function webappUrl() {
  let url = await cache.get('webapp_url');
  if (url) return url;
  url = await kv.get('webapp_url');
  if (url) await cache.set('webapp_url', url, { ttl: 3600 });
  return url || null;
}

/** Mini App'ni ochadigan tugma (ilova ulanmagan bo'lsa null). */
export async function openApp() {
  const url = await webappUrl();
  return url ? kb([[{ text: T.WEBAPP_BUTTON, web_app: { url } }]]) : null;
}
