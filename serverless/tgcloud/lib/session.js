// /today, /new, /review va kartochkalar (app/handlers/session.py).
import { T, fmt } from './texts.js';
import * as K from './kb.js';
import * as S from './store.js';
import { fmtDay } from './dates.js';
import { escapeHtml as e, reply } from './send.js';

export const REVIEW_LIMIT = 50;
export const EXTRA_COUNT = 5;

function example(w) {
  if (!w.example_en) return '';
  return fmt(T.CARD_EXAMPLE, { example_en: e(w.example_en), example_uz: e(w.example_uz) });
}

export async function renderCard(sess) {
  const idx = sess.pos;
  const card = sess.cards[idx];
  const w = await S.getWord(card.w);
  const n = sess.cards.length;
  const tr = e(w.transcription);
  if (card.t === 'new') {
    const text = fmt(T.CARD_NEW, { i: idx + 1, n, word: e(w.word), transcription: tr, translation: e(w.translation_uz) }) + example(w);
    return [text, K.cardNew(sess.id, idx)];
  }
  if (sess.revealed) {
    const answer = fmt(T.CARD_ANSWER, { word: e(w.word), transcription: tr, translation: e(w.translation_uz) }) + example(w);
    return [fmt(T.CARD_REV_REVEALED, { i: idx + 1, n, answer }), K.cardRevealed(sess.id, idx)];
  }
  const text = card.d === 'en'
    ? fmt(T.CARD_REV_EN, { i: idx + 1, n, word: e(w.word) })
    : fmt(T.CARD_REV_UZ, { i: idx + 1, n, translation: e(w.translation_uz) });
  return [text, K.cardHidden(sess.id, idx)];
}

/** Takrorlashlar oldin (eng eskisi birinchi), keyin yangi so'zlar. Yo'nalish navbatma-navbat. */
export function buildCards(reviewIds, newIds) {
  return [
    ...reviewIds.map((w, i) => ({ w, t: 'rev', d: i % 2 === 0 ? 'en' : 'uz' })),
    ...newIds.map((w) => ({ w, t: 'new', d: 'en' })),
  ];
}

export function levelExhaustedReply(level) {
  const nxt = S.nextLevel(level);
  if (nxt) return [fmt(T.LEVEL_EXHAUSTED, { level }), K.levelUp(nxt)];
  return [T.ALL_LEVELS_DONE, null];
}

/** Mashg'ulot kartalarini tanlaydi (bot va ilova uchun umumiy). */
export async function pickCards(user, kind, day) {
  const uid = user.user_id;
  let reviewIds = [], newIds = [];
  if (kind === 'today' || kind === 'review') reviewIds = await S.dueIds(uid, day, REVIEW_LIMIT);
  if (kind === 'today' || kind === 'new') newIds = await S.pickNew(uid, user.level, await S.remainingNew(uid, day, user));
  if (kind === 'extra') newIds = await S.pickNew(uid, user.level, EXTRA_COUNT);
  return buildCards(reviewIds, newIds);
}

export async function startSession(userId, kind) {
  const user = await S.getUser(userId);
  if (!user || !user.onboarded) { await reply(userId, T.NEED_START); return; }
  const day = S.userToday(user);
  const cards = await pickCards(user, kind, day);
  if (!cards.length) {
    const unseen = await S.unseenCount(userId, user.level);
    if (kind === 'review') {
      let text = T.NO_REVIEW;
      const nd = await S.nextDueDate(userId);
      if (nd) text += fmt(T.NEXT_REVIEW, { date: fmtDay(nd) });
      await reply(userId, text);
    } else if (unseen === 0) {
      const [text, kb] = levelExhaustedReply(user.level);
      await reply(userId, text, kb);
    } else if (kind === 'new') {
      await reply(userId, fmt(T.NEW_DONE_TODAY, { n: user.daily_new }), K.extraNew());
    } else {
      await reply(userId, T.TODAY_DONE, K.extraNew());
    }
    return;
  }
  const sid = await S.createSession(userId, kind, day, cards);
  const [text, kb] = await renderCard(await S.getSession(sid));
  await reply(userId, text, kb);
}

export async function summaryText(userId, sess) {
  const user = await S.getUser(userId);
  const day = S.userToday(user);
  let text = T.SUMMARY;
  if (sess.learned) text += fmt(T.SUMMARY_NEW, { n: sess.learned });
  if (sess.correct || sess.wrong) text += fmt(T.SUMMARY_REV, { c: sess.correct, w: sess.wrong });
  let kb = null;
  if (await S.isDayComplete(userId, day)) {
    const streak = await S.markDayDone(userId, day);
    text += fmt(T.SUMMARY_DAY_DONE, { streak });
  } else {
    const [due, nw] = await S.todayPlan(userId, day, user);
    text += fmt(T.SUMMARY_LEFT, { due, new: nw });
    kb = K.continueToday();
  }
  if ((await S.unseenCount(userId, user.level)) === 0) {
    const [extra, lvlKb] = levelExhaustedReply(user.level);
    text += '\n\n' + extra;
    if (lvlKb) kb = K.merge(lvlKb, kb);
  }
  return [text, kb];
}
