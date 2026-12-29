import * as S from '../lib/store.js';
import { normalizeWord } from '../lib/flows.js';
import { caller, fail } from '../lib/web.js';

export default async function (input, ctx) {
  const user = await caller(ctx);
  const uid = user.user_id;
  const word = normalizeWord(String(input.word || ''));
  const translation = String(input.translation || '').trim().slice(0, 200);
  const example = String(input.example || '').trim().slice(0, 300);
  if (!word) throw fail("So'zni lotin harflarida yozing (masalan: sunrise).");
  const day = S.userToday(user);
  if (await S.findWord(word, uid)) return { status: 'exists' };
  const glob = await S.findWord(word, S.GLOBAL_OWNER);
  if (glob) {
    if (await S.hasUserWord(uid, glob.id)) return { status: 'exists' };
    await S.learn(uid, glob.id, day);
    return { status: 'added', translation: glob.translation_uz };
  }
  if (!translation) throw fail('Tarjimasini yozing.');
  const wid = await S.addCustomWord(uid, word, translation, example);
  await S.learn(uid, wid, day);
  return { status: 'added', translation };
}
