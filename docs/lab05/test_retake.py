from datetime import date
import pytest
from student_portal.retake import NoRetakeDateError, retake_date
def test_retake_on_weekday_seven_days_after_exam():
    # ≤спит у понед≥лок 2026-11-02 -> +7 дн≥в = понед≥лок 2026-11-09 (робочий день)
    assert retake_date(date(2026, 11, 2), date(2026, 12, 20)) == date(2026, 11, 9)
def test_retake_triangulation_across_weekdays():
    # “р≥ангул€ц≥€: ≥спит у в≥второк -> +7 дн≥в = в≥второк 2026-11-10
    assert retake_date(date(2026, 11, 3), date(2026, 12, 20)) == date(2026, 11, 10)
def test_retake_skips_saturday_and_sunday():
    # ≤спит у суботу 2026-10-31 -> +7 дн≥в = субота 2026-11-07 -> нд 2026-11-08 -> пн 2026-11-09
    assert retake_date(date(2026, 10, 31), date(2026, 12, 20)) == date(2026, 11, 9)
def test_retake_skips_holiday_and_chained_holidays():
    # 2026-11-09 (пн) ≥ 2026-11-10 (вт) Ч св€та -> перенесенн€ на середу 2026-11-11
    holidays = {date(2026, 11, 9), date(2026, 11, 10)}
    assert retake_date(date(2026, 11, 2), date(2026, 12, 20), holidays=holidays) == date(2026, 11, 11)
def test_retake_on_exact_semester_end_is_allowed():
    # ћ≥н≥мальна допустима дата +7 дн≥в зб≥гаЇтьс€ з останн≥м днем семестру
    assert retake_date(date(2026, 11, 2), date(2026, 11, 9)) == date(2026, 11, 9)
def test_retake_after_semester_end_raises_error():
    with pytest.raises(NoRetakeDateError, match="2026-11-08"):
        retake_date(date(2026, 11, 2), date(2026, 11, 8))