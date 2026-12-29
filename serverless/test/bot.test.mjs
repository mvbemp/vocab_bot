import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { state, resetDb, db, BotApiError } from 'sdk';
import * as srs from '../tgcloud/lib/srs.js';
import * as S from '../tgcloud/lib/store.js';
import { localNow, addDays } from '../tgcloud/lib/dates.js';
import onMessage from '../tgcloud/handlers/message.js';
import onCallback from '../tgcloud/handlers/callback_query.js';
import onMember from '../tgcloud/handlers/my_chat_member.js';
import { processUser, dueReminders } from '../tgcloud/tasks/reminders.js';
import importRows from '../tgcloud/tasks/importRows.js';
import epState from '../tgcloud/endpoints/state.js';
import epSettings from '../tgcloud/endpoints/settings.js';
import epSession from '../tgcloud/endpoints/session.js';
import epAnswer from '../tgcloud/endpoints/answer.js';
import epAdd from '../tgcloud/endpoints/add.js';
import epProgress from '../tgcloud/endpoints/progress.js';

const U = 111, U2 = 222;
const msg = (text, uid = U) => ({ message_id: 1, from: { id: uid, is_bot: false }, chat: { id: uid, type: 'private' }, text });
let cbN = 0;
const cb = (data, uid = U) => ({ id: String(++cbN), data, from: { id: uid }, message: { message_id: 5, chat: { id: uid } } });
const sent = () => state.calls.filter((c) => c.method === 'sendMessage');
const lastText = () => { const c = state.calls.filter((x) => x.method === 'sendMessage' || x.method === 'editMessageText'); return c[c.length - 1].params.text; };
const ctx = (uid = U) => ({ initData: { user: { id: uid } } });

async function seed(n = 12, level = 'A1') {
  const rows = [];
  for (let i = 1; i <= n; i++) rows.push({ id: i, word: `word${String.fromCharCode(96 + i)}`, transcription: '/w/', translation_uz: `so'z ${i}`, example_en: `Example ${i}.`, example_uz: `Misol ${i}.`, level, owner_id: 0 });
  await importRows({ table: 'words', rows });
}
async function onboard(uid = U, count = '5') {
  await onMessage(msg('/start', uid));
  await onCallback(cb('cfg:ob:level:A1', uid));
  await onCallback(cb(`cfg:ob:count:${count}`, uid));
  await onCallback(cb('cfg:ob:time:23:59', uid));
}
const today = () => localNow('Asia/Tashkent').day;

beforeEach(() => resetDb());

test('SRS: 1, 2, 7, 30 kun; bilmadim — 1-bosqichga', () => {
  const d0 = '2026-01-01';
  let st = srs.start(d0);
  assert.equal(st.due, '2026-01-02');
  st = srs.review(st, true, st.due); assert.deepEqual([st.stage, st.due], [2, '2026-01-03']);
  st = srs.review(st, true, st.due); assert.deepEqual([st.stage, st.due], [3, '2026-01-08']);
  st = srs.review(st, true, st.due); assert.deepEqual([st.stage, st.due], [4, '2026-01-31']);
  const late = srs.review(st, true, '2026-02-05'); assert.equal(late.mastered, true);
  const back = srs.review({ stage: 3, due: '2026-01-08', mastered: false }, false, '2026-01-10');
  assert.deepEqual([back.stage, back.due], [1, '2026-01-11']);
  assert.equal(srs.isDue({ stage: 1, due: '2026-01-02', mastered: false }, '2026-01-01'), false);
});

test('onboarding va bugungi mashg\'ulot, ikki marta bosish hisoblanmaydi', async () => {
  await seed();
  await onboard();
  const u = await S.getUser(U);
  assert.deepEqual([u.level, u.daily_new, u.remind_time, u.onboarded], ['A1', 5, '23:59', 1]);
  state.calls.length = 0;
  await onMessage(msg('▶️ Boshlash'));
  assert.match(lastText(), /Yangi so'z<\/b> \(1\/5\)/);
  const sess = (await db.get("SELECT * FROM sessions WHERE user_id = 111"));
  for (let i = 0; i < 5; i++) {
    await onCallback(cb(`c:${sess.id}:${i}:l`));
    await onCallback(cb(`c:${sess.id}:${i}:l`)); // ikkinchi bosish
  }
  const s2 = await S.getSession(sess.id);
  assert.equal(s2.learned, 5);
  assert.equal(s2.finished, 1);
  assert.match(lastText(), /Bugungi reja bajarildi! Ketma-ket kunlar: <b>1<\/b>/);
  assert.equal(await db.get('SELECT COUNT(*) AS n FROM user_words').then((r) => r.n), 5);
  await onMessage(msg('/today'));
  assert.match(lastText(), /Bugungi mashg'ulot bajarildi/);
});

test('takrorlash: muddati o\'tgan so\'zlar oldin, bildim/bilmadim', async () => {
  await seed();
  await onboard();
  const d = today();
  await S.learn(U, 1, addDays(d, -3));
  await S.learn(U, 2, addDays(d, -1));
  await db.run(`UPDATE user_words SET due_date = '${addDays(d, -2)}' WHERE word_id = 1`);
  await onMessage(msg('/review'));
  const sess = await db.get('SELECT * FROM sessions ORDER BY id DESC LIMIT 1');
  const cards = JSON.parse(sess.cards);
  assert.deepEqual(cards.map((c) => [c.w, c.d]), [[1, 'en'], [2, 'uz']]);
  await onCallback(cb(`c:${sess.id}:0:r`));
  assert.match(lastText(), /🇺🇿 <b>so'z 1<\/b>/);
  await onCallback(cb(`c:${sess.id}:0:y`));
  await onCallback(cb(`c:${sess.id}:1:r`));
  await onCallback(cb(`c:${sess.id}:1:n`));
  const w1 = await S.getUserWord?.(U, 1) ?? await db.get('SELECT * FROM user_words WHERE word_id = 1');
  const w2 = await db.get('SELECT * FROM user_words WHERE word_id = 2');
  assert.deepEqual([w1.stage, w1.due_date], [2, addDays(d, 1)]);
  assert.deepEqual([w2.stage, w2.due_date], [1, addDays(d, 1)]);
  assert.match(lastText(), /To'g'ri: <b>1<\/b>\n❌ Xato: <b>1<\/b>/);
});

test('so\'z qo\'shish suhbati va lug\'atdagi so\'z', async () => {
  await seed();
  await onboard();
  await onMessage(msg('➕ So\'z qo\'shish'));
  await onMessage(msg('Sun Rise'));
  assert.match(lastText(), /<b>sun rise<\/b> so'zining/);
  await onMessage(msg('quyosh chiqishi'));
  await onCallback(cb('add:skip'));
  assert.match(lastText(), /sun rise<\/b> — quyosh chiqishi qo'shildi/);
  await onMessage(msg('/add'));
  await onMessage(msg('worda'));
  assert.match(lastText(), /lug'atda bor ekan/);
  await onMessage(msg('/add'));
  await onMessage(msg('sun rise'));
  assert.match(lastText(), /avval qo'shgansiz/);
  await onMessage(msg('/add'));
  await onMessage(msg('12345'));
  assert.match(lastText(), /faqat lotin harflari/);
  await onMessage(msg('/cancel'));
  assert.equal((await S.getUser(U)).fsm, null);
});

test('maxsus vaqt va sozlamalar', async () => {
  await seed();
  await onboard();
  await onMessage(msg('/settings'));
  await onCallback(cb('set:time'));
  await onCallback(cb('cfg:st:time:custom'));
  await onMessage(msg('25:00'));
  assert.match(lastText(), /Vaqt noto'g'ri/);
  await onMessage(msg('7.30'));
  assert.equal((await S.getUser(U)).remind_time, '07:30');
  assert.match(lastText(), /Saqlandi/);
});

test('eslatmalar: kuniga bir marta, tarmoq xatosida qayta urinadi, bloklasa to\'xtaydi', async () => {
  await seed();
  await onboard();
  await db.run("UPDATE users SET remind_time = '09:00', last_morning_sent = NULL");
  const now = { day: today(), hm: '09:01' };
  let u = await S.getUser(U);
  assert.deepEqual(dueReminders(u, now), ['morning']);
  state.failFor.set('sendMessage', new BotApiError(502, 'Bad Gateway'));
  assert.equal(await processUser(u, now), null);
  assert.equal((await S.getUser(U)).last_morning_sent, null); // belgi qaytarildi
  state.failFor.clear();
  u = await S.getUser(U);
  assert.equal(await processUser(u, now), 'morning');
  assert.match(lastText(), /Takrorlash vaqti keldi/);
  u = await S.getUser(U);
  assert.equal(await processUser(u, now), null); // takror yuborilmaydi
  const eve = { day: now.day, hm: '20:00' };
  assert.equal(await processUser(await S.getUser(U), eve), 'evening');
  assert.equal(await processUser(await S.getUser(U), eve), null);
  // bloklagan foydalanuvchi
  await db.run('UPDATE users SET last_morning_sent = NULL, last_evening_sent = NULL');
  state.failFor.set('sendMessage', new BotApiError(403, 'Forbidden: bot was blocked by the user'));
  await processUser(await S.getUser(U), now);
  assert.equal((await S.getUser(U)).active, 0);
  state.failFor.clear();
  await onMember({ chat: { id: U, type: 'private' }, new_chat_member: { status: 'member' } });
  assert.equal((await S.getUser(U)).active, 1);
});

test('Mini App endpointlari: oqim, ikki joyda takror hisob yo\'q, begona mashg\'ulot', async () => {
  await seed();
  let st = await epState({}, ctx());
  assert.equal(st.onboarded, false);
  await assert.rejects(epSettings({ daily_new: 7 }, ctx()), (e) => e.parameters.code === 400);
  st = await epSettings({ level: 'A1', daily_new: 5, remind_time: '23:59' }, ctx());
  assert.deepEqual([st.onboarded, st.plan.new], [true, 5]);
  const s = await epSession({ kind: 'today' }, ctx());
  assert.equal(s.cards.length, 5);
  assert.equal(s.cards[0].audio, true);
  await assert.rejects(epAnswer({ sid: s.sid, idx: 0, result: 'learn' }, ctx(U2)), (e) => e.parameters.code === 404);
  let r;
  for (let i = 0; i < 5; i++) r = await epAnswer({ sid: s.sid, idx: i, result: 'learn' }, ctx());
  assert.equal(r.finished, true);
  assert.deepEqual([r.summary.learned, r.summary.day_done, r.summary.streak], [5, true, 1]);
  const again = await epAnswer({ sid: s.sid, idx: 4, result: 'learn' }, ctx());
  assert.equal(again.counted, false);
  // eski mashg'ulot yopilgan bo'lsa — 409
  const d = today();
  await db.run(`UPDATE user_words SET due_date = '${d}' WHERE word_id IN (1, 2)`);
  const a = await epSession({ kind: 'review' }, ctx());
  await onMessage(msg('/review')); // botda yangisi boshlandi
  await assert.rejects(epAnswer({ sid: a.sid, idx: 0, result: 'known' }, ctx()), (e) => e.parameters.code === 409);
  // botda takrorlandi → ilovada qayta hisoblanmaydi
  const bs = await db.get('SELECT * FROM sessions ORDER BY id DESC LIMIT 1');
  await onCallback(cb(`c:${bs.id}:0:y`));
  const c = await epSession({ kind: 'review' }, ctx());
  assert.equal(c.cards.length, 1);
  const add = await epAdd({ word: 'Moonlight', translation: 'oy nuri' }, ctx());
  assert.equal(add.status, 'added');
  assert.equal((await epAdd({ word: 'moonlight' }, ctx())).status, 'exists');
  const p = await epProgress({}, ctx());
  assert.equal(p.total_words, 6);
  assert.equal(p.custom_words, 1);
  assert.equal(p.daily.length, 30);
  assert.equal(p.daily[29].learned, 5);
  assert.equal(p.this_week.reviewed, 1);
  assert.equal(p.achievements[0].done, true);
});

test('stats va help xabarlari', async () => {
  await seed();
  await onboard();
  await onMessage(msg('📊 Natijalarim'));
  assert.match(lastText(), /📊 <b>Statistika<\/b>[\s\S]*A1: <code>░{10}<\/code> 0% \(0\/12\)/);
  await onMessage(msg('❓ Yordam'));
  assert.match(sent().at(-1).params.text, /Qanday ishlaydi/);
});
