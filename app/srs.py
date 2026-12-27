"""Intervalli takrorlash algoritmi.

So'z o'rganilgan kundan 1, 2, 7 va 30 kun o'tib takrorlanadi. Keyingi sana har
doim oxirgi HAQIQIY takrorlash kunidan hisoblanadi, bosqichlar orasi:
1, 1, 5, 23 kun. Shuning uchun kechikkan takrorlash jadvalni buzmaydi: kechikkan
kundan boshlab keyingi oraliq qo'shiladi.

Bosqichlar:
  1 - 1-takrorlash kutilmoqda (o'rganilgandan 1 kun keyin)
  2 - 2-takrorlash (yana 1 kundan keyin, jami 2)
  3 - 3-takrorlash (yana 5 kundan keyin, jami 7)
  4 - 4-takrorlash (yana 23 kundan keyin, jami 30)
  4-bosqichdan "Bildim" bilan o'tilsa - so'z yodlangan.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

# INTERVALS[i] - i-bosqichga o'tishda qo'shiladigan kunlar.
# INTERVALS[0] - o'rganilgan kundan 1-takrorlashgacha.
INTERVALS: tuple[int, ...] = (1, 1, 5, 23)
FIRST_STAGE = 1
LAST_STAGE = len(INTERVALS)  # 4


@dataclass(frozen=True)
class CardState:
    stage: int
    due: date | None
    mastered: bool = False


def start(learned_on: date) -> CardState:
    """Yangi so'z o'rganildi: ertaga 1-takrorlash."""
    return CardState(stage=FIRST_STAGE, due=learned_on + timedelta(days=INTERVALS[0]))


def is_due(state: CardState, today: date) -> bool:
    return not state.mastered and state.due is not None and state.due <= today


def review(state: CardState, known: bool, today: date) -> CardState:
    """Takrorlash natijasini qo'llaydi. `today` - haqiqiy takrorlash kuni."""
    if state.mastered:
        return state
    if not known:
        # 1-bosqichga qaytadi va ertaga yana so'raladi.
        return CardState(stage=FIRST_STAGE, due=today + timedelta(days=1))
    if state.stage >= LAST_STAGE:
        return CardState(stage=LAST_STAGE, due=None, mastered=True)
    return CardState(
        stage=state.stage + 1,
        due=today + timedelta(days=INTERVALS[state.stage]),
    )
