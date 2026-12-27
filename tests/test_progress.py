from datetime import date

from app.progress import _current_run, _longest_run, bar


def test_runs():
    d = date(2026, 1, 10)
    days = [date(2026, 1, x) for x in (1, 2, 3, 5, 6, 9, 10)]
    assert _longest_run(days) == 3
    assert _current_run(set(days), d) == 2
    assert _current_run(set(days), date(2026, 1, 11)) == 2  # bugun hali o'qimagan — seriya saqlanadi
    assert _current_run(set(days), date(2026, 1, 12)) == 0


def test_bar():
    assert bar(5, 10) == "▓▓▓▓▓░░░░░"
    assert bar(0, 0) == "░" * 10
