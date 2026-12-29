// Xavfsiz yuborish: bloklagan foydalanuvchi botni yiqitmaydi (app/safe_send.py).
import { api, BotApiError } from 'sdk';
import { setActive } from './store.js';

export const OK = 'ok', FAILED = 'failed', RETRY = 'retry';

export function escapeHtml(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

export async function send(chatId, text, replyMarkup) {
  try {
    await api.sendMessage({
      chat_id: chatId, text, parse_mode: 'HTML',
      link_preview_options: { is_disabled: true },
      ...(replyMarkup ? { reply_markup: replyMarkup } : {}),
    });
    return OK;
  } catch (e) {
    if (e instanceof BotApiError) {
      if (e.code === 403) { await setActive(chatId, false); return FAILED; }
      if (e.code === 429 || e.code >= 500) return RETRY;
      console.warn('sendMessage rad etildi', { chatId, code: e.code, description: e.description });
      return FAILED;
    }
    console.warn('sendMessage tarmoq xatosi', String(e));
    return RETRY;
  }
}

/** Foydalanuvchiga javob (handlerlar uchun): xato bo'lsa jim o'tadi. */
export async function reply(chatId, text, replyMarkup) {
  return (await send(chatId, text, replyMarkup)) === OK;
}

/** Xabarni tahrirlaydi; bo'lmasa (eski xabar) yangisini yuboradi. */
export async function edit(message, text, replyMarkup) {
  try {
    await api.editMessageText({
      chat_id: message.chat.id, message_id: message.message_id, text, parse_mode: 'HTML',
      link_preview_options: { is_disabled: true },
      ...(replyMarkup ? { reply_markup: replyMarkup } : {}),
    });
  } catch (e) {
    if (e instanceof BotApiError && /not modified/i.test(e.description || '')) return;
    await send(message.chat.id, text, replyMarkup);
  }
}

export async function removeKeyboard(message) {
  try {
    await api.editMessageReplyMarkup({ chat_id: message.chat.id, message_id: message.message_id });
  } catch (e) { /* allaqachon o'chirilgan */ }
}

export async function answerCb(cb, text, showAlert = false) {
  try {
    await api.answerCallbackQuery({ callback_query_id: cb.id, ...(text ? { text, show_alert: showAlert } : {}) });
  } catch (e) { /* eskirgan callback */ }
}
