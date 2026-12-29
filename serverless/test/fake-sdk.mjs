// Mahalliy sinov uchun platforma `sdk` modulining taqlidi (node:sqlite asosida).
import { DatabaseSync } from 'node:sqlite';

export class BotApiError extends Error {
  constructor(code, description, method) { super(description); this.code = code; this.description = description; this.method = method; }
}
export class EndpointError extends Error {
  constructor(description, parameters) { super(description); this.description = description; this.parameters = parameters; }
}

const DDL = `
CREATE TABLE users (user_id INTEGER PRIMARY KEY, level TEXT, daily_new INTEGER NOT NULL DEFAULT 10,
  remind_time TEXT NOT NULL DEFAULT '09:00', tz TEXT NOT NULL DEFAULT 'Asia/Tashkent', onboarded INTEGER NOT NULL DEFAULT 0,
  active INTEGER NOT NULL DEFAULT 1, last_morning_sent TEXT, last_evening_sent TEXT, streak INTEGER NOT NULL DEFAULT 0,
  last_done_date TEXT, created_at TEXT NOT NULL, fsm TEXT, fsm_data TEXT);
CREATE TABLE words (id INTEGER PRIMARY KEY AUTOINCREMENT, word TEXT NOT NULL COLLATE NOCASE, transcription TEXT NOT NULL DEFAULT '',
  translation_uz TEXT NOT NULL, example_en TEXT NOT NULL DEFAULT '', example_uz TEXT NOT NULL DEFAULT '', level TEXT NOT NULL,
  owner_id INTEGER NOT NULL DEFAULT 0, UNIQUE (word, owner_id));
CREATE TABLE user_words (user_id INTEGER NOT NULL, word_id INTEGER NOT NULL, stage INTEGER NOT NULL, due_date TEXT,
  learned_on TEXT NOT NULL, last_review TEXT, mastered INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (user_id, word_id));
CREATE TABLE sessions (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, kind TEXT NOT NULL, day TEXT NOT NULL,
  cards TEXT NOT NULL, pos INTEGER NOT NULL DEFAULT 0, revealed INTEGER NOT NULL DEFAULT 0, correct INTEGER NOT NULL DEFAULT 0,
  wrong INTEGER NOT NULL DEFAULT 0, learned INTEGER NOT NULL DEFAULT 0, finished INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE answers (session_id INTEGER NOT NULL, card_index INTEGER NOT NULL, result TEXT NOT NULL, PRIMARY KEY (session_id, card_index));
`;

export const state = { conn: null, calls: [], failFor: new Map(), kv: new Map() };
export function resetDb() {
  state.conn = new DatabaseSync(':memory:');
  state.conn.exec(DDL);
  state.calls.length = 0;
  state.failFor.clear();
  state.kv.clear();
}
resetDb();

class Sql {
  constructor(text, params) { this.text = text; this.params = params; }
}
let pc = 0;
export function sql(strings, ...vals) {
  let text = '';
  const params = {};
  strings.forEach((s, i) => {
    text += s;
    if (i < vals.length) {
      const v = vals[i];
      if (v instanceof Sql) { text += v.text; Object.assign(params, v.params); }
      else { const k = `p${++pc}`; text += `:${k}`; params[k] = typeof v === 'boolean' ? (v ? 1 : 0) : v === undefined ? null : v; }
    }
  });
  return new Sql(text, params);
}
function norm(q, params) {
  if (q instanceof Sql) return [q.text, q.params];
  const p = {};
  for (const [k, v] of Object.entries(params || {})) p[k.replace(/^[:@$]/, '')] = v;
  return [q, p];
}
const prep = (q, params) => { const [t, p] = norm(q, params); return [state.conn.prepare(t), p]; };
const plain = (r) => (r ? { ...r } : r);
export const db = {
  async run(q, params) {
    const [st, p] = prep(q, params);
    if (/\bRETURNING\b/i.test(st.sourceSQL)) {
      const rows = st.all(p).map(plain);
      return { rowsAffected: rows.length, lastInsertRowid: 0, rows };
    }
    const r = st.run(p);
    return { rowsAffected: Number(r.changes), lastInsertRowid: Number(r.lastInsertRowid), rows: [] };
  },
  async all(q, params) { const [st, p] = prep(q, params); return st.all(p).map(plain); },
  async get(q, params) { const [st, p] = prep(q, params); return plain(st.get(p)) ?? null; },
};

export const api = new Proxy({}, {
  get: (_, method) => async (params = {}) => {
    state.calls.push({ method, params });
    const f = state.failFor.get(method);
    if (f) throw f;
    if (method === 'sendMessage') return { message_id: state.calls.length, chat: { id: params.chat_id } };
    return true;
  },
});

const store = (m) => ({
  async get(k) { return m.has(k) ? m.get(k) : null; },
  async set(k, v) { m.set(k, v); return true; },
  async delete(k) { return m.delete(k); },
});
export const kv = store(state.kv);
export const cache = store(new Map());
export const tasks = { async enqueue() {} };
export class InputFile {}
// sdk/db schema DSL (schema.js ni import qilish uchun yetarli)
const col = () => new Proxy({}, { get: () => () => col() });
export const table = () => ({});
export const integer = col, text = col, index = col, unique = col, primaryKey = col;
