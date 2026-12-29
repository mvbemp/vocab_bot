// Barcha matnli xabarlar: buyruqlar, pastki menyu, suhbat holatlari (so'z qo'shish, vaqt).
import { T } from '../lib/texts.js';
import * as S from '../lib/store.js';
import * as F from '../lib/flows.js';
import { startSession } from '../lib/session.js';
import { reply } from '../lib/send.js';

export default async function (message) {
  const from = message.from;
  if (!from || from.is_bot || message.chat.type !== 'private') return;
  await S.ensureUser(from.id);
  let user = await S.getUser(from.id);
  const text = (message.text || '').trim();
  if (!text) return;

  // Pastki menyu: har qanday holatda ishlaydi va boshlangan jarayonni bekor qiladi.
  const menu = {
    [T.MENU_START]: async () => { await F.clearState(from.id); await startSession(from.id, 'today'); },
    [T.MENU_STATS]: async () => { await F.clearState(from.id); await F.cmdStats(user); },
    [T.MENU_ADD]: async () => { await F.cmdAdd(user); },
    [T.MENU_SETTINGS]: async () => { await F.cmdSettings(user); },
    [T.MENU_HELP]: async () => { await F.clearState(from.id); await F.cmdHelp(user); },
  };
  if (menu[text]) return menu[text]();

  if (text.startsWith('/')) {
    const cmd = text.slice(1).split(/[\s@]/)[0].toLowerCase();
    switch (cmd) {
      case 'start': return F.cmdStart(user);
      case 'settings': return F.cmdSettings(user);
      case 'cancel': await F.clearState(from.id); return reply(from.id, T.CANCELLED);
      case 'add': return F.cmdAdd(user);
      case 'today': return startSession(from.id, 'today');
      case 'new': return startSession(from.id, 'new');
      case 'review': return startSession(from.id, 'review');
      case 'stats': return F.cmdStats(user);
      case 'help': return F.cmdHelp(user);
      default: return;
    }
  }

  switch (user.fsm) {
    case 'time': return F.onTimeText(user, text);
    case 'add_word': return F.onAddWord(user, text);
    case 'add_translation': return F.onAddTranslation(user, text);
    case 'add_example': return reply(from.id, await F.saveAdded(user, text.slice(0, 300)));
    default:
      if (user.onboarded) await reply(from.id, T.MENU_HINT);
  }
}
