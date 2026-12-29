// Shaxsiy rivojlanish (app/progress.py bilan bir xil).
import { db } from 'sdk';
import { sql } from 'sdk/db';
import { addDays } from './dates.js';
import { LEVELS } from './store.js';

export const ACHIEVEMENTS = [
  ['first', '🌱', "Birinchi so'z", 'words', 1],
  ['w50', '📗', "50 ta so'z", 'words', 50],
  ['w100', '📘', "100 ta so'z", 'words', 100],
  ['w300', '📚', "300 ta so'z", 'words', 300],
  ['w1000', '🏛', "1000 ta so'z", 'words', 1000],
  ['m10', '🎓', '10 ta yodlangan', 'mastered', 10],
  ['m100', '🧠', '100 ta yodlangan', 'mastered', 100],
  ['s3', '🔥', "3 kun to'xtovsiz", 'best_streak', 3],
  ['s7', '⚡', "7 kun to'xtovsiz", 'best_streak', 7],
  ['s30', '🏆', "30 kun to'xtovsiz", 'best_streak', 30],
];

export function longestRun(days) {
  let best = 0, run = 0, prev = null;
  for (const d of days) {
    run = prev && d === addDays(prev, 1) ? run + 1 : 1;
    best = Math.max(best, run);
    prev = d;
  }
  return best;
}

export function currentRun(daySet, today) {
  let d = daySet.has(today) ? today : addDays(today, -1);
  let n = 0;
  while (daySet.has(d)) { n++; d = addDays(d, -1); }
  return n;
}

const N = (x) => Number(x || 0);

export async function progress(userId, today, days = 30) {
  const rows = await db.all(sql`SELECT s.day AS day,
      SUM(a.result = 'learn') AS learned, SUM(a.result = 'known') AS known, SUM(a.result = 'unknown') AS unknown
    FROM answers a JOIN sessions s ON s.id = a.session_id
    WHERE s.user_id = ${userId} GROUP BY s.day ORDER BY s.day`);
  const byDay = new Map(rows.map((r) => [r.day, r]));
  const active = rows.map((r) => r.day);

  const start = addDays(today, -(days - 1));
  const daily = [];
  for (let i = 0; i < days; i++) {
    const d = addDays(start, i);
    const r = byDay.get(d);
    daily.push({ date: d, learned: r ? N(r.learned) : 0, reviewed: r ? N(r.known) + N(r.unknown) : 0 });
  }
  const weekSum = (offset) => {
    const lo = addDays(today, -(6 + offset)), hi = addDays(today, -offset);
    const sel = active.filter((d) => d >= lo && d <= hi).map((d) => byDay.get(d));
    return {
      learned: sel.reduce((s, r) => s + N(r.learned), 0),
      reviewed: sel.reduce((s, r) => s + N(r.known) + N(r.unknown), 0),
      days: sel.length,
    };
  };
  const known = rows.reduce((s, r) => s + N(r.known), 0);
  const unknown = rows.reduce((s, r) => s + N(r.unknown), 0);

  const lvlRows = await db.all(sql`SELECT w.level AS level, COUNT(*) AS total, COUNT(uw.word_id) AS seen,
      COALESCE(SUM(uw.mastered), 0) AS mastered
    FROM words w LEFT JOIN user_words uw ON uw.word_id = w.id AND uw.user_id = ${userId}
    WHERE w.owner_id = 0 GROUP BY w.level`);
  const lv = new Map(lvlRows.map((r) => [r.level, r]));
  const levels = LEVELS.map((L) => ({
    level: L, total: N(lv.get(L)?.total), seen: N(lv.get(L)?.seen), mastered: N(lv.get(L)?.mastered),
  }));

  const st = await db.get(sql`SELECT SUM(mastered = 0 AND stage = 1) AS s1, SUM(mastered = 0 AND stage = 2) AS s2,
      SUM(mastered = 0 AND stage = 3) AS s3, SUM(mastered = 0 AND stage = 4) AS s4,
      SUM(mastered = 1) AS m, COUNT(*) AS total
    FROM user_words WHERE user_id = ${userId}`);
  const stages = [N(st?.s1), N(st?.s2), N(st?.s3), N(st?.s4)];
  const mastered = N(st?.m), totalWords = N(st?.total);
  const custom = await db.get(sql`SELECT COUNT(*) AS n FROM user_words uw JOIN words w ON w.id = uw.word_id
    WHERE uw.user_id = ${userId} AND w.owner_id = ${userId}`);

  const best = longestRun(active);
  const values = { words: totalWords, mastered, best_streak: best };
  const achievements = ACHIEVEMENTS.map(([key, emoji, title, kind, goal]) => ({
    key, emoji, title, done: values[kind] >= goal, have: Math.min(values[kind], goal), goal,
  }));

  return {
    daily,
    this_week: weekSum(0),
    last_week: weekSum(7),
    total_words: totalWords,
    custom_words: N(custom?.n),
    mastered,
    stages,
    accuracy: known + unknown ? Math.round((known * 100) / (known + unknown)) : null,
    reviews_total: known + unknown,
    active_days: active.length,
    current_streak: currentRun(new Set(active), today),
    best_streak: best,
    levels,
    achievements,
  };
}

/** Matnli progress chizig'i: ▓▓▓▓░░░░░░ */
export function bar(done, total, width = 10) {
  const filled = total ? Math.round((width * done) / total) : 0;
  return '▓'.repeat(filled) + '░'.repeat(width - filled);
}
