// Mini App endpointlari uchun umumiy qism (app/webapp.py).
import { EndpointError } from 'sdk';
import * as S from './store.js';

/** initData'ni platforma tekshirgan; foydalanuvchini bazaga qo'shadi. */
export async function caller(ctx) {
  const u = ctx && ctx.initData && ctx.initData.user;
  if (!u || !u.id) throw new EndpointError('Foydalanuvchi aniqlanmadi.', { code: 401 });
  await S.ensureUser(u.id);
  return S.getUser(u.id);
}

export const fail = (message, code = 400) => new EndpointError(message, { code });

export async function state(uid) {
  const user = await S.getUser(uid);
  const day = S.userToday(user);
  const [due, nw] = user.onboarded ? await S.todayPlan(uid, day, user) : [0, 0];
  const st = await S.stats(uid, day);
  return {
    today: day,
    onboarded: !!user.onboarded,
    level: user.level,
    daily_new: user.daily_new,
    remind_time: user.remind_time,
    levels: S.LEVELS,
    plan: { due, new: nw },
    stats: st,
    next_level: user.level && st.unseen === 0 ? S.nextLevel(user.level) : null,
    next_review: await S.nextDueDate(uid),
  };
}

export async function card(idx, c) {
  const w = await S.getWord(c.w);
  return {
    idx, id: w.id, type: c.t, dir: c.d, word: w.word, transcription: w.transcription || '',
    translation: w.translation_uz, example_en: w.example_en || '', example_uz: w.example_uz || '',
    audio: w.owner_id === S.GLOBAL_OWNER, // lug'at so'zlari uchun tayyor ovoz fayllari bor
  };
}
