// Baza bilan ishlash (app/db.py ning JavaScript nusxasi). Barcha ma'lumotlar user_id bo'yicha ajratilgan.
import { db } from 'sdk';
import { sql } from 'sdk/db';
import * as srs from './srs.js';
import { addDays, localNow, DEFAULT_TZ } from './dates.js';

export const LEVELS = ['A1', 'A2', 'B1', 'B2', 'C1'];
export const GLOBAL_OWNER = 0;
const USER_FIELDS = new Set([
  'level', 'daily_new', 'remind_time', 'tz', 'onboarded', 'active',
  'last_morning_sent', 'last_evening_sent', 'streak', 'last_done_date', 'fsm', 'fsm_data',
]);
const REMINDER_FIELDS = new Set(['last_morning_sent', 'last_evening_sent']);

const nowIso = () => new Date().toISOString().slice(0, 19) + '+00:00';
const one = async (q) => (await db.get(q)) || null;
const scalar = async (q) => {
  const r = await db.get(q);
  return r ? Number(Object.values(r)[0] || 0) : 0;
};

export function nextLevel(level) {
  const i = LEVELS.indexOf(level);
  return i >= 0 && i + 1 < LEVELS.length ? LEVELS[i + 1] : null;
}

// ---------- so'zlar ----------
export const getWord = (id) => one(sql`SELECT * FROM words WHERE id = ${id}`);

export const findWord = (word, ownerId) =>
  one(sql`SELECT * FROM words WHERE word = ${word.trim()} AND owner_id = ${ownerId}`);

export async function addCustomWord(userId, word, translation, exampleEn = '', exampleUz = '', transcription = '') {
  const r = await db.run(sql`INSERT INTO words (word, transcription, translation_uz, example_en, example_uz, level, owner_id)
    VALUES (${word.trim()}, ${transcription}, ${translation.trim()}, ${exampleEn.trim()}, ${exampleUz.trim()}, 'custom', ${userId})
    RETURNING id`);
  return r.rows[0].id;
}

export const hasUserWord = async (userId, wordId) =>
  !!(await db.get(sql`SELECT 1 AS x FROM user_words WHERE user_id = ${userId} AND word_id = ${wordId}`));

export const unseenCount = (userId, level) => scalar(sql`SELECT COUNT(*) AS n FROM words w
  WHERE w.owner_id = 0 AND w.level = ${level}
    AND NOT EXISTS (SELECT 1 FROM user_words uw WHERE uw.user_id = ${userId} AND uw.word_id = w.id)`);

export async function pickNew(userId, level, limit) {
  if (limit <= 0) return [];
  const rows = await db.all(sql`SELECT w.id AS id FROM words w
    WHERE w.owner_id = 0 AND w.level = ${level}
      AND NOT EXISTS (SELECT 1 FROM user_words uw WHERE uw.user_id = ${userId} AND uw.word_id = w.id)
    ORDER BY w.id LIMIT ${limit}`);
  return rows.map((r) => r.id);
}

// ---------- foydalanuvchilar ----------
export async function ensureUser(userId, tz = DEFAULT_TZ) {
  await db.run(sql`INSERT INTO users (user_id, tz, created_at) VALUES (${userId}, ${tz}, ${nowIso()})
    ON CONFLICT (user_id) DO UPDATE SET active = 1 WHERE active = 0`);
}

export const getUser = (userId) => one(sql`SELECT * FROM users WHERE user_id = ${userId}`);

export async function updateUser(userId, fields) {
  const keys = Object.keys(fields);
  if (!keys.length) return;
  for (const k of keys) if (!USER_FIELDS.has(k)) throw new Error(`Noma'lum maydon: ${k}`);
  const params = { ':uid': userId };
  const cols = keys.map((k, i) => { params[`:v${i}`] = fields[k]; return `${k} = :v${i}`; });
  await db.run(`UPDATE users SET ${cols.join(', ')} WHERE user_id = :uid`, params);
}

export const setActive = (userId, active) =>
  db.run(sql`UPDATE users SET active = ${active ? 1 : 0} WHERE user_id = ${userId}`);

export const activeUsers = () => db.all(sql`SELECT * FROM users WHERE onboarded = 1 AND active = 1`);

export const userToday = (user) => localNow(user ? user.tz : DEFAULT_TZ).day;

/** Eslatmani shu kun uchun "band qiladi". Bir kunda faqat bir marta true. */
export async function claimReminder(userId, field, day) {
  if (!REMINDER_FIELDS.has(field)) throw new Error(field);
  const r = await db.run(`UPDATE users SET ${field} = :d WHERE user_id = :u AND (${field} IS NULL OR ${field} != :d)`,
    { ':d': day, ':u': userId });
  return r.rowsAffected === 1;
}

/** Yuborilmay qolgan eslatma belgisini qaytaradi — keyingi daqiqada qayta urinadi. */
export async function releaseReminder(userId, field, day, previous) {
  if (!REMINDER_FIELDS.has(field)) throw new Error(field);
  await db.run(`UPDATE users SET ${field} = :p WHERE user_id = :u AND ${field} = :d`,
    { ':p': previous ?? null, ':u': userId, ':d': day });
}

// ---------- kunlik hisob ----------
export const learnedToday = (userId, day) => scalar(sql`SELECT COUNT(*) AS n FROM user_words uw
  JOIN words w ON w.id = uw.word_id
  WHERE uw.user_id = ${userId} AND uw.learned_on = ${day} AND w.owner_id = 0`);

export async function remainingNew(userId, day, user = null) {
  user = user || await getUser(userId);
  if (!user || !user.level) return 0;
  const left = Math.max(0, user.daily_new - await learnedToday(userId, day));
  if (!left) return 0;
  return Math.min(left, await unseenCount(userId, user.level));
}

export async function dueIds(userId, day, limit = 1000) {
  const rows = await db.all(sql`SELECT word_id FROM user_words
    WHERE user_id = ${userId} AND mastered = 0 AND due_date <= ${day}
    ORDER BY due_date, stage, word_id LIMIT ${limit}`);
  return rows.map((r) => r.word_id);
}

export const dueCount = (userId, day) => scalar(sql`SELECT COUNT(*) AS n FROM user_words
  WHERE user_id = ${userId} AND mastered = 0 AND due_date <= ${day}`);

export async function nextDueDate(userId) {
  const r = await db.get(sql`SELECT MIN(due_date) AS d FROM user_words WHERE user_id = ${userId} AND mastered = 0`);
  return r && r.d ? r.d : null;
}

export async function todayPlan(userId, day, user = null) {
  return [await dueCount(userId, day), await remainingNew(userId, day, user)];
}

export async function isDayComplete(userId, day) {
  const [due, nw] = await todayPlan(userId, day);
  return due === 0 && nw === 0;
}

// ---------- o'rganish va takrorlash ----------
export async function learn(userId, wordId, day) {
  const st = srs.start(day);
  const r = await db.run(sql`INSERT INTO user_words (user_id, word_id, stage, due_date, learned_on, mastered)
    VALUES (${userId}, ${wordId}, ${st.stage}, ${st.due}, ${day}, 0)
    ON CONFLICT (user_id, word_id) DO NOTHING`);
  return r.rowsAffected === 1;
}

/** Takrorlash natijasini qo'llaydi. So'z bugun allaqachon takrorlangan bo'lsa (muddati o'tmagan) — false. */
export async function review(userId, wordId, known, day) {
  const row = await one(sql`SELECT * FROM user_words WHERE user_id = ${userId} AND word_id = ${wordId}`);
  if (!row) return false;
  const state = { stage: row.stage, due: row.due_date, mastered: !!row.mastered };
  if (!srs.isDue(state, day)) return false;
  const nw = srs.review(state, known, day);
  // Shartli yangilash: ikki joyda bir vaqtda bosilsa ham faqat bittasi o'tadi.
  const r = await db.run(sql`UPDATE user_words SET stage = ${nw.stage}, due_date = ${nw.due}, mastered = ${nw.mastered ? 1 : 0},
      last_review = ${day}
    WHERE user_id = ${userId} AND word_id = ${wordId} AND stage = ${row.stage} AND due_date IS ${row.due_date}
      AND mastered = 0`);
  return r.rowsAffected === 1;
}

// ---------- mashg'ulotlar ----------
export async function createSession(userId, kind, day, cards) {
  // Eski tugallanmagan mashg'ulotlar yopiladi: ularning tugmalari endi ishlamaydi.
  await db.run(sql`UPDATE sessions SET finished = 1 WHERE user_id = ${userId} AND finished = 0`);
  const r = await db.run(sql`INSERT INTO sessions (user_id, kind, day, cards, created_at)
    VALUES (${userId}, ${kind}, ${day}, ${JSON.stringify(cards)}, ${nowIso()}) RETURNING id`);
  return r.rows[0].id;
}

export async function getSession(sid) {
  const row = await one(sql`SELECT * FROM sessions WHERE id = ${sid}`);
  if (!row) return null;
  row.cards = JSON.parse(row.cards);
  return row;
}

export async function reveal(sid, userId, idx) {
  const r = await db.run(sql`UPDATE sessions SET revealed = 1
    WHERE id = ${sid} AND user_id = ${userId} AND pos = ${idx} AND finished = 0 AND revealed = 0`);
  return r.rowsAffected === 1;
}

/**
 * Kartaga javob. Bir karta uchun faqat bir marta hisoblanadi: avval mashg'ulot pozitsiyasi
 * shartli ravishda (pos = idx) suriladi — ikkinchi bosish shu yerda to'xtaydi.
 * result: 'known' | 'unknown' | 'learn'
 */
export async function answer(sid, userId, idx, result, day) {
  if (!['known', 'unknown', 'learn'].includes(result)) throw new Error(result);
  const sess = await getSession(sid);
  if (!sess || sess.user_id !== userId || sess.finished || sess.pos !== idx) return false;
  const card = sess.cards[idx];
  if (!card) return false;
  if ((result === 'learn') !== (card.t === 'new')) return false;
  const finished = idx + 1 >= sess.cards.length ? 1 : 0;
  const claim = await db.run(sql`UPDATE sessions SET pos = pos + 1, revealed = 0, finished = ${finished}
    WHERE id = ${sid} AND user_id = ${userId} AND pos = ${idx} AND finished = 0`);
  if (claim.rowsAffected !== 1) return false;
  await db.run(sql`INSERT INTO answers (session_id, card_index, result) VALUES (${sid}, ${idx}, ${result})
    ON CONFLICT (session_id, card_index) DO NOTHING`);
  let counts = true;
  if (result === 'learn') await learn(userId, card.w, day);
  // So'z shu kuni boshqa joyda (bot/ilova) takrorlangan bo'lsa, qayta hisoblanmaydi.
  else counts = await review(userId, card.w, result === 'known', day);
  const c = counts && result === 'known' ? 1 : 0;
  const w = counts && result === 'unknown' ? 1 : 0;
  const l = result === 'learn' ? 1 : 0;
  if (c || w || l) {
    await db.run(sql`UPDATE sessions SET correct = correct + ${c}, wrong = wrong + ${w}, learned = learned + ${l}
      WHERE id = ${sid}`);
  }
  return true;
}

// ---------- statistika ----------
export async function markDayDone(userId, day) {
  const user = await getUser(userId);
  if (user.last_done_date === day) return user.streak;
  const streak = user.last_done_date === addDays(day, -1) ? user.streak + 1 : 1;
  await updateUser(userId, { streak, last_done_date: day });
  return streak;
}

export function currentStreak(user, day) {
  const last = user.last_done_date;
  return last && last >= addDays(day, -1) ? user.streak : 0;
}

export async function stats(userId, day) {
  const row = await db.get(sql`SELECT SUM(mastered = 1) AS mastered, SUM(mastered = 0) AS learning
    FROM user_words WHERE user_id = ${userId}`);
  const user = await getUser(userId);
  return {
    mastered: Number(row?.mastered || 0),
    learning: Number(row?.learning || 0),
    due: await dueCount(userId, day),
    streak: currentStreak(user, day),
    level: user.level,
    unseen: user.level ? await unseenCount(userId, user.level) : 0,
  };
}
