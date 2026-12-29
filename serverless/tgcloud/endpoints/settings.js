import * as S from '../lib/store.js';
import { parseTime, timeFields } from '../lib/flows.js';
import { caller, state, fail } from '../lib/web.js';

export default async function (input, ctx) {
  const user = await caller(ctx);
  const uid = user.user_id;
  const fields = {};
  if ('level' in input) {
    if (!S.LEVELS.includes(input.level)) throw fail("Noto'g'ri daraja.");
    fields.level = input.level;
  }
  if ('daily_new' in input) {
    if (![5, 10, 15].includes(input.daily_new)) throw fail("Kunlik so'zlar soni 5, 10 yoki 15 bo'lishi kerak.");
    fields.daily_new = input.daily_new;
  }
  if ('remind_time' in input) {
    const t = parseTime(String(input.remind_time));
    if (!t) throw fail("Vaqtni SS:DD ko'rinishida kiriting, masalan 08:30.");
    Object.assign(fields, timeFields(user, t)); // bugungi eslatma darhol kelib qolmasin
  }
  if (!user.onboarded && !(fields.level || user.level)) throw fail('Darajani tanlang.');
  fields.onboarded = 1;
  await S.updateUser(uid, fields);
  return state(uid);
}
