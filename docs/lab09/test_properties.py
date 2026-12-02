from datetime import date, timedelta
from hypothesis import assume, example, given
from hypothesis import strategies as st
import pytest
from student_portal.grades import Grade
from student_portal.people import Funding, Student
from student_portal.retake import NoRetakeDateError, retake_date
from student_portal.scholarship import Scholarship, scholarship
@pytestmark = pytest.mark.integration
BASE_DATE = date(2026, 10, 1)
dates_st = st.dates(min_value=date(2025, 1, 1), max_value=date(2027, 12, 31))
holidays_st = st.frozensets(dates_st, max_size=15)
def oracle_retake_date(exam_date: date, semester_end: date, holidays: set[date]) -> date:
    """Еталонний перебір днів для перевірки Р-21."""
    cur = exam_date + timedelta(days=7)
    while cur <= semester_end:
        if cur.weekday() < 5 and cur not in holidays:
            return cur
        cur += timedelta(days=1)
    raise NoRetakeDateError(semester_end.isoformat())
# 1. Еталон (Oracle) для Р-21
@given(exam_date=dates_st, semester_end=dates_st, holidays=holidays_st)
def test_retake_matches_oracle(exam_date, semester_end, holidays):
    try:
        actual = retake_date(exam_date, semester_end, holidays=holidays)
    except NoRetakeDateError:
        with pytest.raises(NoRetakeDateError):
            oracle_retake_date(exam_date, semester_end, set(holidays))
    else:
        expected = oracle_retake_date(exam_date, semester_end, set(holidays))
        assert actual == expected
        assert actual >= exam_date + timedelta(days=7)
        assert actual <= semester_end
        assert actual.weekday() < 5
        assert actual not in holidays
# 2. Метаморфічна властивість для Р-21
@given(
    exam_date=dates_st,
    semester_end=dates_st,
    holidays=holidays_st,
    extra_holiday=dates_st,
    extend_days=st.integers(min_value=1, max_value=30),
)
def test_retake_metamorphic_extend_semester_and_unrelated_holiday(
    exam_date, semester_end, holidays, extra_holiday, extend_days
):
    try:
        base_result = retake_date(exam_date, semester_end, holidays=holidays)
    except NoRetakeDateError:
        assume(False)
    # Подовження семестру не змінює вже знайдену найближчу дату
    extended_end = min(date(2027, 12, 31), semester_end + timedelta(days=extend_days))
    assert retake_date(exam_date, extended_end, holidays=holidays) == base_result
    # Додавання свята в день, що не збігається з результатом, не змінює результат
    assume(extra_holiday != base_result)
    assert retake_date(exam_date, semester_end, holidays=holidays | {extra_holiday}) == base_result
# 3. Монотонність для Р-17
@given(
    other_scores=st.lists(st.integers(min_value=60, max_value=100), min_size=1, max_size=6),
    low_score=st.integers(min_value=60, max_value=100),
    high_score=st.integers(min_value=60, max_value=100),
)
def test_scholarship_monotonicity_improving_worst_grade(other_scores, low_score, high_score):
    low, high = sorted((low_score, high_score))
    rank = {
        Scholarship.NONE: 0,
        Scholarship.REGULAR: 1,
        Scholarship.INCREASED: 2,
    }
    grades_before = [Grade(f"C{i}", s, BASE_DATE) for i, s in enumerate([low, *other_scores])]
    grades_after = [Grade(f"C{i}", s, BASE_DATE) for i, s in enumerate([high, *other_scores])]
    s_before = Student(1, "Тест", "Студент", grades_before, funding=Funding.BUDGET)
    s_after = Student(1, "Тест", "Студент", grades_after, funding=Funding.BUDGET)
    assert rank[scholarship(s_after)] >= rank[scholarship(s_before)]
# 4а. Інваріант для Р-17 зі стратегією "будь-які оцінки 0-100 і одна Fx"
@given(
    scores=st.lists(st.integers(min_value=0, max_value=100), min_size=0, max_size=8),
    fx_score=st.integers(min_value=35, max_value=59),
)
def test_scholarship_invariant_any_fx_naive_strategy(scores, fx_score):
    grades = [Grade(f"C{i}", s, BASE_DATE) for i, s in enumerate(scores)]
    grades.append(Grade("FX", fx_score, BASE_DATE))
    student = Student(1, "Тест", "Студент", grades, funding=Funding.BUDGET)
    assert scholarship(student) == Scholarship.NONE
# 4б. Інваріант для Р-17 зі стратегією за класом еквівалентності (високі бали + одна Fx)
# Позначте xfail(strict=True) з номером вашого issue, якщо виявляє відомий дефект з ЛР 3
@pytest.mark.xfail(strict=True, reason="відомий дефект #3")
@example(passing_scores=[95, 95, 95], fx_score=55)
@given(
    passing_scores=st.lists(st.integers(min_value=85, max_value=100), min_size=2, max_size=6),
    fx_score=st.integers(min_value=35, max_value=59),
)
def test_scholarship_invariant_fx_equivalence_class_strategy(passing_scores, fx_score):
    grades = [Grade(f"C{i}", s, BASE_DATE) for i, s in enumerate(passing_scores)]
    grades.append(Grade("FX", fx_score, BASE_DATE))
    student = Student(1, "Тест", "Студент", grades, funding=Funding.BUDGET)
    assert scholarship(student) == Scholarship.NONE