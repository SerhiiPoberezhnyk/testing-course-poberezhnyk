from datetime import date
import pytest
from student_portal.transcript import transcript
from student_portal.people import Student, Funding
from student_portal.grades import Grade
# --------------------------------------------------
# Допоміжні функції
# --------------------------------------------------
def make_student(
    grades=None,
    funding=Funding.BUDGET,
    group_name=None
):
    return Student(
        id=1,
        first_name="Олена",
        last_name="Коваль",
        grades=grades if grades is not None else [],
        funding=funding
    )
def make_grade(course, score, graded_on=date(2026, 1, 1)):
    return Grade(
        course=course,
        score=score,
        graded_on=graded_on
    )
def expected_row(course, credits, score, ects, national):
    return (
        f"{course:<22}"
        f"{credits:>8}"
        f"{score:>6}"
        f"{ects:>6}"
        f"  {national}"
    )
# --------------------------------------------------
# Р-28. Заголовок академічної довідки
# --------------------------------------------------
def test_transcript_title():
    """Перевірка заголовка академічної довідки."""
    student = make_student()
    result = transcript(student)
    assert result.startswith(
        "АКАДЕМІЧНА ДОВІДКА\n"
    )
def test_transcript_student_information():
    """Перевірка прізвища, імені та ID студента."""
    student = make_student()
    result = transcript(student)
    assert "Студент: Коваль Олена (id 1)\n" in result
def test_transcript_with_group():
    """Перевірка відображення назви групи."""
    student = make_student()
    result = transcript(student, group_name="КН-11")
    assert "Студент: Коваль Олена (id 1), група КН-11\n" in result
def test_transcript_without_group():
    """Якщо групу не задано, її назва не відображається."""
    student = make_student()
    result = transcript(student)
    assert "група" not in result
# --------------------------------------------------
# Форма навчання
# --------------------------------------------------
def test_budget_funding():
    """Перевірка державної форми навчання."""
    student = make_student(funding=Funding.BUDGET)
    result = transcript(student)
    assert (
        "Форма навчання: державне замовлення\n"
        in result
    )
def test_contract_funding():
    """Перевірка контрактної форми навчання."""
    student = make_student(funding=Funding.CONTRACT)
    result = transcript(student)
    assert "Форма навчання: контракт\n" in result
# --------------------------------------------------
# Відсутність оцінок
# --------------------------------------------------
def test_transcript_without_grades():
    """Без оцінок після заголовка має бути лише відповідний рядок."""
    student = make_student()
    result = transcript(student)
    assert result == (
        "АКАДЕМІЧНА ДОВІДКА\n"
        "Студент: Коваль Олена (id 1)\n"
        "Форма навчання: державне замовлення\n"
        "Оцінок немає\n"
    )
# --------------------------------------------------
# Структура таблиці
# --------------------------------------------------
def test_table_separator():
    """Перевірка розділювачів таблиці з 50 дефісів."""
    student = make_student([
        make_grade("Python", 95)
    ])
    result = transcript(student)
    separator = "-" * 50
    assert result.count(separator + "\n") == 2
def test_table_header():
    """Перевірка заголовків стовпців таблиці."""
    student = make_student([
        make_grade("Python", 95)
    ])
    result = transcript(student)
    assert (
        "Дисципліна              Кредити  Бали  ECTS  Оцінка\n"
        in result
    )
def test_table_column_formatting():
    student = make_student([
        make_grade("Python", 95)
    ])
    result = transcript(student)
    expected = expected_row(
        "Python", 5, 95, "A", "відмінно"
    )
    assert expected + "\n" in result
    assert len(expected) == 52
    assert expected[0:22] == "Python".ljust(22)
    assert expected[22:30] == "5".rjust(8)
    assert expected[30:36] == "95".rjust(6)
    assert expected[36:42] == "A".rjust(6)
    assert expected[42:44] == "  "
    assert expected[44:] == "відмінно"
def test_each_output_line_ends_with_newline():
    """Кожен рядок довідки повинен закінчуватися символом нового рядка."""
    student = make_student([
        make_grade("Python", 95)
    ])
    result = transcript(student)
    assert result.endswith("\n")
    for line in result.splitlines(keepends=True):
        assert line.endswith("\n")
# --------------------------------------------------
# Сортування дисциплін
# --------------------------------------------------
def test_courses_sorted_alphabetically():
    """Дисципліни повинні бути відсортовані за назвою."""
    student = make_student([
        make_grade("Python", 95),
        make_grade("Веброзробка", 85),
        make_grade("Алгоритми", 90),
        make_grade("Бази даних", 88)
    ])
    result = transcript(student)
    courses = [
        "Алгоритми",
        "Бази даних",
        "Веброзробка",
        "Python"
    ]
    positions = [
        result.index(course)
        for course in courses
    ]
    assert positions == sorted(positions)
# --------------------------------------------------
# Вибір останньої оцінки
# --------------------------------------------------
def test_latest_grade_by_date():
    """Зараховується оцінка з найпізнішою датою."""
    student = make_student([
        make_grade("Python", 75, date(2026, 1, 1)),
        make_grade("Python", 95, date(2026, 1, 10)),
        make_grade("Python", 80, date(2026, 1, 5))
    ])
    result = transcript(student)
    assert expected_row(
        "Python", 5, 95, "A", "відмінно"
    ) + "\n" in result
    assert expected_row(
        "Python", 5, 75, "C", "добре"
    ) + "\n" not in result
def test_latest_grade_when_dates_are_equal():
    """За однакової дати зараховується пізніше додана оцінка."""
    student = make_student([
        make_grade("Python", 75, date(2026, 1, 1)),
        make_grade("Python", 95, date(2026, 1, 1))
    ])
    result = transcript(student)
    assert expected_row(
        "Python", 5, 95, "A", "відмінно"
    ) + "\n" in result
    assert expected_row(
        "Python", 5, 75, "C", "добре"
    ) + "\n" not in result
# --------------------------------------------------
# Кредити ЄКТС
# --------------------------------------------------
@pytest.mark.parametrize(
    "course, expected_credits",
    [
        ("Python", 5),
        ("Бази даних", 4),
        ("Алгоритми", 5),
        ("Веброзробка", 4),
        ("Операційні системи", 3),
        ("Комп'ютерні мережі", 3)
    ]
)
def test_course_credits(course, expected_credits):
    """Перевірка кількості кредитів для різних дисциплін."""
    student = make_student([
        make_grade(course, 90)
    ])
    result = transcript(student)
    assert expected_row(
        course, expected_credits, 90, "A", "відмінно"
    ) + "\n" in result
# --------------------------------------------------
# Шкала ECTS
# --------------------------------------------------
@pytest.mark.parametrize(
    "score, expected_ects, expected_national",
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
        (0, "Fx", "незадовільно")
    ]
)
def test_ects_and_national_grades(
    score,
    expected_ects,
    expected_national
):
    """Перевірка відповідності балів шкалам ECTS та національній."""
    student = make_student([
        make_grade("Python", score)
    ])
    result = transcript(student)
    expected = expected_row(
        "Python",
        5,
        score,
        expected_ects,
        expected_national
    )
    assert expected + "\n" in result
# --------------------------------------------------
# Підсумок кредитів
# --------------------------------------------------
def test_total_credits():
    """Перевірка суми кредитів усіх дисциплін."""
    student = make_student([
        make_grade("Python", 95),
        make_grade("Бази даних", 90),
        make_grade("Алгоритми", 85)
    ])
    result = transcript(student)
    # Python: 5, Бази даних: 4, Алгоритми: 5.
    assert "Усього кредитів: 14\n" in result
# --------------------------------------------------
# Зважений середній бал
# --------------------------------------------------
def test_weighted_average():
    """Перевірка середнього бала з урахуванням кредитів."""
    student = make_student([
        make_grade("Python", 95),       # 5 кредитів
        make_grade("Бази даних", 90),   # 4 кредити
    ])
    result = transcript(student)
    # (95 * 5 + 90 * 4) / 9 = 92.777...
    assert (
        "Середній бал (зважений за кредитами): 92,8\n"
        in result
    )
def test_weighted_average_rounding_half_up():
    """Перевірка округлення половини вгору."""
    student = make_student([
        make_grade("Дисципліна А", 90),
        make_grade("Дисципліна Б", 90),
        make_grade("Дисципліна В", 90),
        make_grade("Дисципліна Г", 91)
    ])
    result = transcript(student)
    # Усі дисципліни мають по 3 кредити.
    # (90*3 + 90*3 + 90*3 + 91*3) / 12 = 90.25
    # Округлення до десятих: 90.3.
    assert (
        "Середній бал (зважений за кредитами): 90,3\n"
        in result
    )
# --------------------------------------------------
# Академічні борги
# --------------------------------------------------
def test_no_academic_debts():
    """Якщо немає Fx, повинно відображатися повідомлення про відсутність боргів."""
    student = make_student([
        make_grade("Python", 95),
        make_grade("Бази даних", 60)
    ])
    result = transcript(student)
    assert "Боргів немає\n" in result
def test_academic_debts():
    """Перевірка відображення дисциплін з оцінкою Fx."""
    student = make_student([
        make_grade("Python", 50),
        make_grade("Бази даних", 90),
        make_grade("Алгоритми", 40)
    ])
    result = transcript(student)
    assert "Борги: Алгоритми, Python\n" in result
def test_academic_debts_sorted():
    """Академічні борги повинні відповідати порядку таблиці."""
    student = make_student([
        make_grade("Python", 50),
        make_grade("Веброзробка", 30),
        make_grade("Бази даних", 40)
    ])
    result = transcript(student)
    debt_line = "Борги: Бази даних, Веброзробка, Python\n"
    assert debt_line in result
def test_recovered_debt_is_not_displayed():
    """Якщо остання оцінка позитивна, дисципліна не є боргом."""
    student = make_student([
        make_grade("Python", 40, date(2026, 1, 1)),
        make_grade("Python", 90, date(2026, 1, 10))
    ])
    result = transcript(student)
    assert "Боргів немає\n" in result
    assert "Борги: Python" not in result