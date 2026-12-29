import { caller, state } from '../lib/web.js';

export default async function (input, ctx) {
  const user = await caller(ctx);
  return state(user.user_id);
}
