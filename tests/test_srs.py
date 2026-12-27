from datetime import date, timedelta

from app import srs

D0 = date(2026, 1, 1)


def days(n: int) -> date:
    return D0 + timedelta(days=n)


def test_start_due_tomorrow():
    st = srs.start(D0)
    assert st.stage == 1 and st.due == days(1) and not st.mastered


def test_correct_answers_follow_1_2_7_30_schedule():
    st = srs.start(D0)
    reviewed_on = []
    while not st.mastered:
        today = st.due
        reviewed_on.append((today - D0).days)
        st = srs.review(st, known=True, today=today)
    assert reviewed_on == [1, 2, 7, 30]
    assert st.mastered and st.due is None


def test_wrong_answer_resets_to_stage_1_and_due_tomorrow():
    st = srs.start(D0)
    st = srs.review(st, True, days(1))
    st = srs.review(st, True, days(2))
    assert st.stage == 3
    st = srs.review(st, False, days(7))
    assert st.stage == 1 and st.due == days(8) and not st.mastered


def test_wrong_on_last_stage_does_not_master():
    st = srs.CardState(stage=4, due=days(30))
    st = srs.review(st, False, days(30))
    assert not st.mastered and st.stage == 1 and st.due == days(31)


def test_late_review_counts_from_actual_day():
    st = srs.start(D0)                       # due day 1
    st = srs.review(st, True, days(4))       # 3 kun kechikdi
    assert st.stage == 2 and st.due == days(5)   # 4 + 1
    st = srs.review(st, True, days(5))
    assert st.due == days(10)                # 5 + 5
    st = srs.review(st, True, days(12))      # 2 kun kechikdi
    assert st.stage == 4 and st.due == days(35)  # 12 + 23


def test_overdue_card_stays_due():
    st = srs.start(D0)
    assert not srs.is_due(st, D0)
    assert srs.is_due(st, days(1))
    assert srs.is_due(st, days(100))


def test_30_day_stage_completion_marks_mastered():
    st = srs.CardState(stage=4, due=days(30))
    st = srs.review(st, True, days(30))
    assert st.mastered and st.due is None
    assert not srs.is_due(st, days(1000))
    # Yodlangan so'zga qayta javob holatni o'zgartirmaydi.
    assert srs.review(st, False, days(31)) == st
