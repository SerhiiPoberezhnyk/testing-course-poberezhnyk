from datetime import date, timedelta
import pytest
@pytestmark = pytest.mark.integration
from student_portal.corrections import (
    CorrectionPeriodError,
    InvalidGradeError,
    correct_grade,
)
from student_portal.grades import Grade
from student_portal.people import Funding, Student
from student_portal.retake import NoRetakeDateError, retake_date
from student_portal.scholarship import Scholarship, scholarship
BASE_DATE = date(2026, 10, 1)
# --- Р-21: retake_date ---
def test_retake_skips_sunday_to_monday():
    # Іспит у неділю 2026-11-01 -> +7 днів = неділя 2026-11-08 -> перенесення на пн 2026-11-09
    assert retake_date(date(2026, 11, 1), date(2026, 12, 20)) == date(2026, 11, 9)
def test_retake_holiday_on_weekend_still_moves_to_monday():
    # +7 днів припадає на суботу 2026-11-07 (яка також у holidays) -> понеділок 2026-11-09
    holidays = {date(2026, 11, 7)}
    assert retake_date(date(2026, 10, 31), date(2026, 12, 20), holidays=holidays) == date(2026, 11, 9)
def test_retake_sunday_followed_by_monday_holiday():
    # Іспит у неділю 2026-11-01 -> +7 днів нд 2026-11-08, пн 2026-11-09 свято -> вт 2026-11-10
    holidays = {date(2026, 11, 9)}
    assert retake_date(date(2026, 11, 1), date(2026, 12, 20), holidays=holidays) == date(2026, 11, 10)
def test_retake_error_when_shifted_date_exceeds_semester_end():
    # +7 днів потрапляє в межі семестру (субота 2026-11-07), але понеділок 2026-11-09 вже після semester_end
    with pytest.raises(NoRetakeDateError, match="2026-11-08"):
        retake_date(date(2026, 10, 31), date(2026, 11, 8))
# --- Р-08: correct_grade ---
def test_correct_grade_boundary_messages_and_immutability():
    grade = Grade("Python", 70, BASE_DATE)
    with pytest.raises(CorrectionPeriodError):
        correct_grade(grade, 85, today=BASE_DATE - timedelta(days=1))
    with pytest.raises(InvalidGradeError):
        correct_grade(grade, -1, today=BASE_DATE)
    with pytest.raises(InvalidGradeError):
        correct_grade(grade, 101, today=BASE_DATE)
# --- Р-17: scholarship ---
def test_scholarship_fx_disqualifies_even_with_high_average():
    grades = [
        Grade("C1", 98, BASE_DATE),
        Grade("C2", 99, BASE_DATE),
        Grade("C3", 59, BASE_DATE),  # межа Fx = 59
    ]
    student = Student(1, "Іван", "Коваль", grades, funding=Funding.BUDGET)
    assert scholarship(student) == Scholarship.NONE
def test_scholarship_minimum_passing_60_does_not_disqualify():
    grades = [
        Grade("C1", 95, BASE_DATE),
        Grade("C2", 95, BASE_DATE),
        Grade("C3", 60, BASE_DATE),  # мінімальний прохідний бал (E)
    ]
    student = Student(1, "Іван", "Коваль", grades, funding=Funding.BUDGET)
    assert scholarship(student) == Scholarship.REGULAR