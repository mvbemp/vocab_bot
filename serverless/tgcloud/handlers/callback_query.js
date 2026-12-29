// Inline tugmalar: sozlash, mashg'ulot kartalari, darajani oshirish, so'z qo'shishda o'tkazib yuborish.
import { T, fmt } from '../lib/texts.js';
import * as S from '../lib/store.js';
import * as F from '../lib/flows.js';
import { renderCard, startSession, summaryText } from '../lib/session.js';
import { answerCb, edit, removeKeyboard, reply } from '../lib/send.js';

const RESULTS = { y: 'known', n: 'unknown', l: 'learn' };
const ANS = { known: T.ANS_KNOW, unknown: T.ANS_DONT, learn: T.ANS_LEARNED };

async function onCard(cb, data) {
  const [, sidS, idxS, act] = data.split(':');
  const sid = Number(sidS), idx = Number(idxS);
  if (!Number.isInteger(sid) || !Number.isInteger(idx)) return answerCb(cb);
  const uid = cb.from.id;
  const sess = await S.getSession(sid);
  if (!sess || sess.user_id !== uid) return answerCb(cb, T.SESSION_GONE, true);
  if (sess.finished || sess.pos !== idx) return answerCb(cb, sess.pos > idx ? T.ALREADY_COUNTED : T.SESSION_GONE);

  if (act === 'r') {
    if (await S.reveal(sid, uid, idx)) {
      const [text, kb] = await renderCard(await S.getSession(sid));
      await edit(cb.message, text, kb);
    }
    return answerCb(cb);
  }
  const result = RESULTS[act];
  if (!result) return answerCb(cb);
  const user = await S.getUser(uid);
  if (!(await S.answer(sid, uid, idx, result, S.userToday(user)))) return answerCb(cb, T.ALREADY_COUNTED);
  await answerCb(cb, ANS[result]);
  const after = await S.getSession(sid);
  const [text, kb] = after.finished ? await summaryText(uid, after) : await renderCard(after);
  await edit(cb.message, text, kb);
}

export default async function (cb) {
  const data = cb.data || '';
  if (!cb.message || !cb.from) return answerCb(cb);
  await S.ensureUser(cb.from.id);

  if (data.startsWith('c:')) return onCard(cb, data);

  if (data === 'go:today' || data === 'go:extra') {
    await answerCb(cb);
    await removeKeyboard(cb.message);
    return startSession(cb.from.id, data.split(':')[1]);
  }
  if (data.startsWith('set:')) {
    await answerCb(cb);
    return F.cbSettingsMenu(cb, data.split(':')[1]);
  }
  if (data.startsWith('cfg:')) {
    const parts = data.split(':');
    await answerCb(cb);
    if (parts.length < 4) return;
    return F.cbConfig(cb, parts[1], parts[2], parts.slice(3).join(':'));
  }
  if (data.startsWith('lvl:')) {
    const level = data.split(':')[1];
    await answerCb(cb);
    if (!S.LEVELS.includes(level)) return;
    await S.updateUser(cb.from.id, { level });
    await removeKeyboard(cb.message);
    return reply(cb.from.id, fmt(T.LEVEL_CHANGED, { level }));
  }
  if (data === 'add:skip') {
    await answerCb(cb);
    const user = await S.getUser(cb.from.id);
    if (user.fsm !== 'add_example') return;
    await removeKeyboard(cb.message);
    return reply(cb.from.id, await F.saveAdded(user, ''));
  }
  return answerCb(cb);
}
