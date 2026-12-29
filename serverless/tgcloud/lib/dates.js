// Sanalar: "YYYY-MM-DD" satrlari bilan ishlaymiz (Python'dagi date.isoformat() bilan bir xil).
export const DEFAULT_TZ = 'Asia/Tashkent';
const FALLBACK_OFFSET_MIN = 300; // Asia/Tashkent: UTC+5, yozgi vaqt yo'q

function partsIn(tz, now) {
  const f = new Intl.DateTimeFormat('en-CA', {
    timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  });
  const p = {};
  for (const x of f.formatToParts(now)) p[x.type] = x.value;
  return { day: `${p.year}-${p.month}-${p.day}`, hm: `${p.hour}:${p.minute}` };
}

/** Foydalanuvchi vaqt mintaqasidagi hozirgi sana va soat: { day: 'YYYY-MM-DD', hm: 'HH:MM' } */
export function localNow(tz = DEFAULT_TZ, now = new Date()) {
  try {
    return partsIn(tz || DEFAULT_TZ, now);
  } catch (e) {
    try { return partsIn(DEFAULT_TZ, now); } catch (e2) {
      const d = new Date(now.getTime() + FALLBACK_OFFSET_MIN * 60000).toISOString();
      return { day: d.slice(0, 10), hm: d.slice(11, 16) };
    }
  }
}

export function addDays(day, n) {
  const d = new Date(day + 'T00:00:00Z');
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

/** 0 = yakshanba, 1 = dushanba ... */
export function weekday(day) {
  return new Date(day + 'T00:00:00Z').getUTCDay();
}

export function fmtDay(day) {
  return `${day.slice(8, 10)}.${day.slice(5, 7)}.${day.slice(0, 4)}`;
}
