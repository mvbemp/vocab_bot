// Foydalanuvchi botni bloklasa — eslatmalar to'xtaydi; qayta ochsa — yana yoqiladi.
import * as S from '../lib/store.js';

export default async function (upd) {
  if (!upd.chat || upd.chat.type !== 'private') return;
  const status = upd.new_chat_member && upd.new_chat_member.status;
  if (status === 'kicked') await S.setActive(upd.chat.id, false);
  else if (status === 'member') await S.ensureUser(upd.chat.id);
}
