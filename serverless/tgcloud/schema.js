import { table, integer, text, index, unique, primaryKey } from 'sdk/db';

// app/db.py dagi jadvallar bilan bir xil (ustun nomlari ham).
export const users = table('users', {
  user_id:           integer('user_id').primaryKey(),
  level:             text('level'),
  daily_new:         integer('daily_new').notNull().default(10),
  remind_time:       text('remind_time').notNull().default('09:00'),
  tz:                text('tz').notNull().default('Asia/Tashkent'),
  onboarded:         integer('onboarded').notNull().default(0),
  active:            integer('active').notNull().default(1),
  last_morning_sent: text('last_morning_sent'),
  last_evening_sent: text('last_evening_sent'),
  streak:            integer('streak').notNull().default(0),
  last_done_date:    text('last_done_date'),
  created_at:        text('created_at').notNull(),
  // suhbat holati (so'z qo'shish, vaqt kiritish): aiogram FSM o'rniga
  fsm:               text('fsm'),
  fsm_data:          text('fsm_data'),
});

export const words = table('words', {
  id:             integer('id').primaryKey({ autoIncrement: true }),
  word:           text('word').notNull().constraint('COLLATE NOCASE'),
  transcription:  text('transcription').notNull().default(''),
  translation_uz: text('translation_uz').notNull(),
  example_en:     text('example_en').notNull().default(''),
  example_uz:     text('example_uz').notNull().default(''),
  level:          text('level').notNull(),
  owner_id:       integer('owner_id').notNull().default(0),
}, (t) => ({
  uq: unique('uq_words_word_owner').on(t.word, t.owner_id),
  lvl: index('idx_words_owner_level').on(t.owner_id, t.level),
}));

export const user_words = table('user_words', {
  user_id:     integer('user_id').notNull(),
  word_id:     integer('word_id').notNull(),
  stage:       integer('stage').notNull(),
  due_date:    text('due_date'),
  learned_on:  text('learned_on').notNull(),
  last_review: text('last_review'),
  mastered:    integer('mastered').notNull().default(0),
}, (t) => ({
  pk: primaryKey({ columns: [t.user_id, t.word_id] }),
  due: index('idx_uw_due').on(t.user_id, t.mastered, t.due_date),
}));

export const sessions = table('sessions', {
  id:         integer('id').primaryKey({ autoIncrement: true }),
  user_id:    integer('user_id').notNull(),
  kind:       text('kind').notNull(),
  day:        text('day').notNull(),
  cards:      text('cards').notNull(),
  pos:        integer('pos').notNull().default(0),
  revealed:   integer('revealed').notNull().default(0),
  correct:    integer('correct').notNull().default(0),
  wrong:      integer('wrong').notNull().default(0),
  learned:    integer('learned').notNull().default(0),
  finished:   integer('finished').notNull().default(0),
  created_at: text('created_at').notNull(),
}, (t) => ({
  usr: index('idx_sessions_user').on(t.user_id, t.finished),
}));

export const answers = table('answers', {
  session_id: integer('session_id').notNull(),
  card_index: integer('card_index').notNull(),
  result:     text('result').notNull(),
}, (t) => ({
  pk: primaryKey({ columns: [t.session_id, t.card_index] }),
}));
