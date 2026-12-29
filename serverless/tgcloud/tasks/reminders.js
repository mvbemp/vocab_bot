// Kunlik eslatmalar (app/scheduler.py). Har daqiqada ishga tushadi (tgcloud.jsonc → schedules).
// last_morning_sent / last_evening_sent bazada saqlangani uchun bir kunda takror yuborilmaydi,
// yuborilmay qolsa (Telegram vaqtincha ishlamasa) belgi qaytariladi va keyingi daqiqada yana urinadi.
import { T, fmt } from '../lib/texts.js';
import * as K from '../lib/kb.js';
import * as S from '../lib/store.js';
import { localNow, addDays, weekday } from '../lib/dates.js';
import { progress } from '../lib/progress.js';
import { send, OK, RETRY } from '../lib/send.js';

export const EVENING_TIME = '20:00';

export function dueReminders(user, now, eveningTime = EVENING_TIME) {
  const kinds = [];
  if (now.hm >= user.remind_time && user.last_morning_sent !== now.day) kinds.push('morning');
  if (user.remind_time < eveningTime && now.hm >= eveningTime && user.last_evening_sent !== now.day) kinds.push('evening');
  return kinds;
}

export async function processUser(user, now = localNow(user.tz)) {
  const kinds = dueReminders(user, now);
  if (!kinds.length) return null;
  const uid = user.user_id, day = now.day;
  const [due, nw] = await S.todayPlan(uid, day, user);
  const prev = { last_morning_sent: user.last_morning_sent, last_evening_sent: user.last_evening_sent };

  const deliver = async (text, claimed) => {
    const status = await send(uid, text, K.startToday());
    if (status === RETRY) for (const f of claimed) await S.releaseReminder(uid, f, day, prev[f]);
    return status === OK;
  };

  if (kinds.includes('morning')) {
    if (!(await S.claimReminder(uid, 'last_morning_sent', day))) return null;
    const claimed = ['last_morning_sent'];
    if (kinds.includes('evening')) {
      // Kechgacha yuborilmagan bo'lsa: bitta eslatma yetarli.
      await S.claimReminder(uid, 'last_evening_sent', day);
      claimed.push('last_evening_sent');
    }
    if (due + nw === 0) return null;
    let text = fmt(T.REMIND_MORNING, { due, new: nw });
    const streak = S.currentStreak(user, day);
    if (streak) text += fmt(T.REMIND_STREAK, { streak });
    if (weekday(day) === 1) { // dushanba: o'tgan haftaning qisqa hisoboti
      const wk = (await progress(uid, addDays(day, -1), 7)).this_week;
      if (wk.learned || wk.reviewed) text += fmt(T.REMIND_WEEKLY, wk);
    }
    return (await deliver(text, claimed)) ? 'morning' : null;
  }

  if (!(await S.claimReminder(uid, 'last_evening_sent', day))) return null;
  if (due + nw === 0) return null;
  return (await deliver(fmt(T.REMIND_EVENING, { due, new: nw }), ['last_evening_sent'])) ? 'evening' : null;
}

export default async function () {
  for (const user of await S.activeUsers()) {
    try {
      await processUser(user);
    } catch (e) {
      console.error('Eslatmada xato', user.user_id, e);
    }
  }
}
