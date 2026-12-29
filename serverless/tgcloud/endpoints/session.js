import * as S from '../lib/store.js';
import { pickCards } from '../lib/session.js';
import { caller, state, card, fail } from '../lib/web.js';

export default async function (input, ctx) {
  const user = await caller(ctx);
  const uid = user.user_id;
  const kind = input.kind || 'today';
  if (!['today', 'review', 'extra'].includes(kind)) throw fail("Noto'g'ri tur.");
  if (!user.onboarded) throw fail('Avval sozlamalarni tanlang.');
  const day = S.userToday(user);
  const cards = await pickCards(user, kind, day);
  if (!cards.length) return { sid: null, cards: [], state: await state(uid) };
  const sid = await S.createSession(uid, kind, day, cards);
  const out = [];
  for (let i = 0; i < cards.length; i++) out.push(await card(i, cards[i]));
  return { sid, cards: out };
}
