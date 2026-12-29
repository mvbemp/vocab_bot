// Ma'lumotlarni ko'chirish: lug'at va eski bazadagi foydalanuvchilar (scripts/migrate_to_serverless.py yuboradi).
// input: { table: 'words' | 'users' | 'user_words' | 'sessions' | 'answers', rows: [ {...}, ... ] }
import { db } from 'sdk';

const COLUMNS = {
  words: ['id', 'word', 'transcription', 'translation_uz', 'example_en', 'example_uz', 'level', 'owner_id'],
  users: ['user_id', 'level', 'daily_new', 'remind_time', 'tz', 'onboarded', 'active', 'last_morning_sent',
    'last_evening_sent', 'streak', 'last_done_date', 'created_at'],
  user_words: ['user_id', 'word_id', 'stage', 'due_date', 'learned_on', 'last_review', 'mastered'],
  sessions: ['id', 'user_id', 'kind', 'day', 'cards', 'pos', 'revealed', 'correct', 'wrong', 'learned', 'finished', 'created_at'],
  answers: ['session_id', 'card_index', 'result'],
};
const KEYS = { words: 'id', users: 'user_id', user_words: 'user_id, word_id', sessions: 'id', answers: 'session_id, card_index' };

export default async function (input) {
  const cols = COLUMNS[input.table];
  if (!cols || !Array.isArray(input.rows)) throw new Error('table/rows kerak');
  let n = 0;
  for (let i = 0; i < input.rows.length; i += 50) {
    const chunk = input.rows.slice(i, i + 50);
    const params = {};
    const values = chunk.map((row, r) => '(' + cols.map((c, j) => {
      const k = `:p${r}_${j}`;
      params[k] = row[c] === undefined ? null : row[c];
      return k;
    }).join(', ') + ')');
    const upd = cols.filter((c) => !KEYS[input.table].split(', ').includes(c)).map((c) => `${c} = excluded.${c}`).join(', ');
    const res = await db.run(`INSERT INTO ${input.table} (${cols.join(', ')}) VALUES ${values.join(', ')}
      ON CONFLICT (${KEYS[input.table]}) DO UPDATE SET ${upd}`, params);
    n += res.rowsAffected;
  }
  console.log(`${input.table}: ${n} qator yozildi`);
  return n;
}
