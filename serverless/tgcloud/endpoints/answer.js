import * as S from '../lib/store.js';
import { caller, state, fail } from '../lib/web.js';

export default async function (input, ctx) {
  const user = await caller(ctx);
  const uid = user.user_id;
  const sid = Number(input.sid), idx = Number(input.idx), result = String(input.result);
  if (!Number.isInteger(sid) || !Number.isInteger(idx)) throw fail("Noto'g'ri so'rov.");
  if (!['known', 'unknown', 'learn'].includes(result)) throw fail("Noto'g'ri javob.");
  let sess = await S.getSession(sid);
  if (!sess || sess.user_id !== uid) throw fail("Mashg'ulot topilmadi.", 404);
  const day = S.userToday(user);
  const counted = await S.answer(sid, uid, idx, result, day);
  // Mashg'ulot boshqa joyda (bot yoki boshqa oyna) yangisi bilan almashtirilgan.
  if (!counted && sess.pos <= idx) throw fail("Bu mashg'ulot yopilgan. Qaytadan boshlang.", 409);
  sess = await S.getSession(sid);
  const out = { counted, finished: !!sess.finished };
  if (sess.finished) {
    const streak = (await S.isDayComplete(uid, day)) ? await S.markDayDone(uid, day) : null;
    out.summary = {
      learned: sess.learned, correct: sess.correct, wrong: sess.wrong,
      day_done: streak !== null, streak,
    };
    out.state = await state(uid);
  }
  return out;
}
