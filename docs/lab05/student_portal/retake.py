from collections.abc import Iterable
from datetime import date, timedelta
class NoRetakeDateError(Exception):
    """¬ин€ток, коли неможливо п≥д≥брати дату перескладанн€ до к≥нц€ семестру."""
def retake_date(
    exam_date: date,
    semester_end: date,
    holidays: Iterable[date] = (),
) -> date:
    """ѕовертаЇ найближчий робочий день перескладанн€ не ран≥ше н≥ж через 7 дн≥в п≥сл€ ≥спиту."""
    holiday_set = set(holidays)
    candidate = exam_date + timedelta(days=7)
    while candidate <= semester_end:
        # weekday(): 0..4 Ч пн..пт, 5 Ч сб, 6 Ч нд
        if candidate.weekday() < 5 and candidate not in holiday_set:
            return candidate
        candidate += timedelta(days=1)
    raise NoRetakeDateError(
        f"Ќеможливо призначити дату перескладанн€ до к≥нц€ семестру ({semester_end.isoformat()})"
    )