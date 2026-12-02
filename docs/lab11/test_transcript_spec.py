"""Тести за специфікацією Р-28 «Академічна довідка»."""
from datetime import date
import pytest
from student_portal.grades import Grade
from student_portal.people import Funding, Student
from student_portal.transcript import transcript
def test_header_with_group_and_budget():
    student = Student(1, "Олена", "Коваль", [], funding=Funding.BUDGET)
    out = transcript(student, "КН-11")
    lines = out.splitlines()
    assert out.endswith("\n")
    assert lines[0] == "АКАДЕМІЧНА ДОВІДКА"
    assert lines[1] == "Студент: Коваль Олена (id 1), група КН-11"
    assert lines[2] == "Форма навчання: державне замовлення"
    assert lines[3] == "Оцінок немає"
def test_header_without_group_and_contract():
    student = Student(2, "Іван", "Петренко", [], funding=Funding.CONTRACT)
    out = transcript(student, "")
    lines = out.splitlines()
    assert lines[1] == "Студент: Петренко Іван (id 2)"
    assert lines[2] == "Форма навчання: контракт"
@pytest.mark.parametrize(
    ("score", "expected_letter", "expected_national"),
    [
        (100, "A", "відмінно"),
        (90, "A", "відмінно"),
        (89, "B", "добре"),
        (82, "B", "добре"),
        (81, "C", "добре"),
        (75, "C", "добре"),
        (74, "D", "задовільно"),
        (67, "D", "задовільно"),
        (66, "E", "задовільно"),
        (60, "E", "задовільно"),
        (59, "Fx", "незадовільно"),
        (0, "Fx", "незадовільно"),
    ],
)
def test_ects_and_national_scale_boundaries(score, expected_letter, expected_national):
    student = Student(
        3,
        "Марія",
        "Сидоренко",
        [Grade("Python", score, date(2026, 10, 1))],
        funding=Funding.BUDGET,
    )
    out = transcript(student, "КН-11")
    assert expected_letter in out
    assert expected_national in out
def test_retake_latest_date_and_same_date_order():
    grades = [
        Grade("Python", 55, date(2026, 9, 1)),
        Grade("Python", 85, date(2026, 10, 1)),
        Grade("Алгоритми", 50, date(2026, 10, 10)),
        Grade("Алгоритми", 78, date(2026, 10, 10)),
    ]
    student = Student(4, "Андрій", "Мельник", grades, funding=Funding.BUDGET)
    out = transcript(student, "КН-11")
    assert "Середній бал (зважений за кредитами): 82,2" in out
    assert "Боргів немає" in out
def test_weighted_average_half_up_rounding_and_debts():
    grades = [
        Grade("Python", 90, date(2026, 10, 1)),
        Grade("Бази даних", 90, date(2026, 10, 1)),
        Grade("Інша дисципліна", 91, date(2026, 10, 1)),
        Grade("Алгоритми", 45, date(2026, 10, 1)),
    ]
    student = Student(5, "Софія", "Ткаченко", grades, funding=Funding.BUDGET)
    out = transcript(student, "КН-11")
    assert "Усього кредитів: 17" in out
    assert "Середній бал (зважений за кредитами): 81,5" in out
    assert "Борги: Алгоритми" in out