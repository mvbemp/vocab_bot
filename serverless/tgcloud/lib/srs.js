// Intervalli takrorlash (app/srs.py bilan bir xil).
// So'z o'rganilgan kundan 1, 2, 7 va 30 kun o'tib takrorlanadi; keyingi sana har doim
// oxirgi HAQIQIY takrorlash kunidan hisoblanadi (oraliqlar 1, 1, 5, 23).
import { addDays } from './dates.js';

export const INTERVALS = [1, 1, 5, 23];
export const FIRST_STAGE = 1;
export const LAST_STAGE = INTERVALS.length;

export function start(learnedOn) {
  return { stage: FIRST_STAGE, due: addDays(learnedOn, INTERVALS[0]), mastered: false };
}

export function isDue(st, today) {
  return !st.mastered && !!st.due && st.due <= today;
}

export function review(st, known, today) {
  if (st.mastered) return st;
  if (!known) return { stage: FIRST_STAGE, due: addDays(today, 1), mastered: false };
  if (st.stage >= LAST_STAGE) return { stage: LAST_STAGE, due: null, mastered: true };
  return { stage: st.stage + 1, due: addDays(today, INTERVALS[st.stage]), mastered: false };
}
