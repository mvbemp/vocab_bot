import * as S from '../lib/store.js';
import { progress } from '../lib/progress.js';
import { caller } from '../lib/web.js';

export default async function (input, ctx) {
  const user = await caller(ctx);
  return progress(user.user_id, S.userToday(user), 30);
}
