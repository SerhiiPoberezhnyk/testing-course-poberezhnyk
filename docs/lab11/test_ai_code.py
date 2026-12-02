from datetime import date
import pytest
from student_portal.transcript import transcript, CREDITS, W
from student_portal.people import Student, Funding
from student_portal.grades import Grade
# ============================================================
# Допоміжна функція для створення студента
# ============================================================
def make_student(grades=None, funding=Funding.BUDGET):
    return Student(
        id=123,
        first_name="Іван",
        last_name="Петренко",
        grades=grades if grades is not None else [],
        funding=funding
    )
def make_grade(course, score, day=1):
    return Grade(
        course=course,
        score=score,
        graded_on=date(2026, 1, day)
    )
# ============================================================
# 1. Перевірка заголовка академічної довідки
# ============================================================
def test_transcript_header():
    student = make_student()
    result = transcript(student)
    assert result.startswith("АКАДЕМІЧНА ДОВІДКА\n")
    assert "Студент: Петренко Іван (id 123)\n" in result
def test_transcript_with_group():
    student = make_student()
    result = transcript(student, "КН-21")
    assert "Студент: Петренко Іван (id 123), група КН-21\n" in result
def test_transcript_without_group():
    student = make_student()
    result = transcript(student, "")
    assert "група" not in result
# ============================================================
# 2. Перевірка форми навчання
# ============================================================
def test_budget_funding():
    student = make_student(funding=Funding.BUDGET)
    result = transcript(student)
    assert "Форма навчання: державне замовлення\n" in result
def test_contract_funding():
    student = make_student(funding=Funding.CONTRACT)
    result = transcript(student)
    assert "Форма навчання: контракт\n" in result
# ============================================================
# 3. Перевірка відсутності оцінок
# ============================================================
def test_student_without_grades():
    student = make_student()
    result = transcript(student)
    assert "Оцінок немає\n" in result
    assert "Усього кредитів" not in result
    assert "Середній бал" not in result
# ============================================================
# 4. Перевірка розділювачів та заголовків таблиці
# ============================================================
def test_table_header():
    student = make_student([
        make_grade("Python", 95)
    ])
    result = transcript(student)
    assert "-" * W in result
    assert "Дисципліна" in result
    assert "Кредити" in result
    assert "Бали" in result
    assert "ECTS" in result
    assert "Оцінка" in result
# ============================================================
# 5. Перевірка всіх меж оцінювання ECTS
# ============================================================
@pytest.mark.parametrize(
    "score, expected_ects, expected_mark",
    [
        (100, "A", "відмінно"),
        (90, "A", "відмінно"),
        (89, "B", "добре"),
        (82, "B", "добре"),
        (81, "C", "добре"),
        (75, "C", "добре"),
        (74, "C", "добре"),
        (67, "D", "незадовільно"),
        (66, "E", "задовільно"),
        (60, "E", "задовільно"),
        (59, "FX", "незадовільно"),
        (35, "FX", "незадовільно"),
        (34, "F", "незадовільно"),
        (0, "F", "незадовільно"),
    ]
)
def test_ects_grading(score, expected_ects, expected_mark):
    student = make_student([
        make_grade("Python", score)
    ])
    result = transcript(student)
    assert expected_ects in result
    assert expected_mark in result
# ============================================================
# 6. Перевірка кредитів дисциплін
# ============================================================
@pytest.mark.parametrize(
    "course, expected_credits",
    [
        ("Python", 5),
        ("Бази даних", 4),
        ("Алгоритми", 5),
        ("Веброзробка", 4),
        ("Нова дисципліна", 3),
    ]
)
def test_course_credits(course, expected_credits):
    student = make_student([
        make_grade(course, 90)
    ])
    result = transcript(student)
    assert f"{expected_credits:>8}" in result
# ============================================================
# 7. Перевірка сортування дисциплін
# ============================================================
def test_courses_are_sorted():
    student = make_student([
        make_grade("Веброзробка", 90),
        make_grade("Python", 90),
        make_grade("Алгоритми", 90),
        make_grade("Бази даних", 90),
    ])
    result = transcript(student)
    positions = [
        result.index("Алгоритми"),
        result.index("Бази даних"),
        result.index("Python"),
        result.index("Веброзробка"),
    ]
    assert positions == sorted(positions)
# ============================================================
# 8. Перевірка використання останньої оцінки
# ============================================================
def test_last_grade_is_used():
    student = make_student([
        make_grade("Python", 95, 1),
        make_grade("Python", 50, 2),
    ])
    result = transcript(student)
    assert "незадовільно" in result
    assert "Борги: Python" in result
def test_latest_grade_by_date_not_list_order():
    student = make_student([
        make_grade("Python", 50, 2),
        make_grade("Python", 95, 1),
    ])
    result = transcript(student)
    assert "відмінно" in result
    assert "Боргів немає" in result
def test_same_date_last_grade_wins():
    student = make_student([
        make_grade("Python", 95, 1),
        make_grade("Python", 40, 1),
    ])
    result = transcript(student)
    assert "Борги: Python" in result
# ============================================================
# 9. Перевірка підрахунку загальної кількості кредитів
# ============================================================
def test_total_credits():
    student = make_student([
        make_grade("Python", 90),
        make_grade("Бази даних", 80),
        make_grade("Нова дисципліна", 70),
    ])
    result = transcript(student)
    # 5 + 4 + 3 = 12
    assert "Усього кредитів: 12\n" in result
# ============================================================
# 10. Перевірка середнього зваженого бала
# ============================================================
def test_weighted_average():
    student = make_student([
        make_grade("Python", 100),
        make_grade("Бази даних", 80),
    ])
    result = transcript(student)
    # (100 * 5 + 80 * 4) / 9 = 91.1
    assert "Середній бал (зважений за кредитами): 91,1\n" in result
def test_weighted_average_rounding():
    student = make_student([
        make_grade("Python", 90),
        make_grade("Бази даних", 91),
    ])
    result = transcript(student)
    # (90 * 5 + 91 * 4) / 9 = 90.444...
    assert "Середній бал (зважений за кредитами): 90,4\n" in result
# ============================================================
# 11. Перевірка академічних боргів
# ============================================================
def test_no_academic_debts():
    student = make_student([
        make_grade("Python", 95),
        make_grade("Алгоритми", 80),
    ])
    result = transcript(student)
    assert "Боргів немає\n" in result
def test_one_academic_debt():
    student = make_student([
        make_grade("Python", 50),
    ])
    result = transcript(student)
    assert "Борги: Python\n" in result
def test_multiple_academic_debts():
    student = make_student([
        make_grade("Python", 30),
        make_grade("Алгоритми", 50),
        make_grade("Бази даних", 90),
    ])
    result = transcript(student)
    assert "Борги: Алгоритми, Python\n" in result
def test_score_60_is_not_a_debt():
    student = make_student([
        make_grade("Python", 60),
    ])
    result = transcript(student)
    assert "Боргів немає\n" in result
# ============================================================
# 12. Перевірка повного результату
# ============================================================
def test_complete_transcript():
    student = make_student(
        grades=[
            make_grade("Python", 95),
            make_grade("Бази даних", 80),
        ],
        funding=Funding.BUDGET
    )
    result = transcript(student, "КН-21")
    assert result.startswith("АКАДЕМІЧНА ДОВІДКА\n")
    assert "Петренко Іван" in result
    assert "група КН-21" in result
    assert "державне замовлення" in result
    assert "Python" in result
    assert "Бази даних" in result
    assert "Усього кредитів: 9" in result
    assert "Боргів немає" in result