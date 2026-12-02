from datetime import date
import pytest
from student_portal.grades import Grade
from student_portal.people import Funding, Student
from student_portal.repository import (
    DuplicateStudentError,
    StudentNotFoundError,
    StudentRepository,
)
from student_portal.status import Status
@pytestmark = pytest.mark.integration
def make_student(
    student_id: int = 1,
    first_name: str = "Олена",
    last_name: str = "Коваль",
    grades: list[Grade] | None = None,
    email: str = "olena@uni.edu",
    funding: Funding = Funding.BUDGET,
    status: Status = Status.ACTIVE,
) -> Student:
    return Student(
        student_id,
        first_name,
        last_name,
        grades if grades is not None else [],
        email=email,
        funding=funding,
        status=status,
    )
def test_create_schema_is_idempotent(repository: StudentRepository):
    repository.create_schema()
    assert repository.find("") == []
def test_add_and_get_returns_equal_student_with_grades_sorted_by_date(repository: StudentRepository):
    g1 = Grade("Алгебра", 85, date(2026, 10, 15))
    g2 = Grade("Фізика", 92, date(2026, 10, 5))
    g3 = Grade("Python", 95, date(2026, 10, 20))
    student = make_student(
        student_id=10,
        first_name="Тарас",
        last_name="Шевченко",
        grades=[g1, g2, g3],
        email="taras@uni.edu",
        funding=Funding.CONTRACT,
        status=Status.ON_LEAVE,
    )
    repository.add(student)
    loaded = repository.get(10)
    expected = make_student(
        student_id=10,
        first_name="Тарас",
        last_name="Шевченко",
        grades=[g2, g1, g3],
        email="taras@uni.edu",
        funding=Funding.CONTRACT,
        status=Status.ON_LEAVE,
    )
    assert loaded == expected
def test_get_nonexistent_student_raises(repository: StudentRepository):
    with pytest.raises(StudentNotFoundError):
        repository.get(9999)
def test_add_duplicate_id_raises_and_preserves_db_state(repository: StudentRepository):
    first = make_student(student_id=1, first_name="Іван", last_name="Франко")
    duplicate = make_student(student_id=1, first_name="Леся", last_name="Українка")
    second = make_student(student_id=2, first_name="Леся", last_name="Українка")
    repository.add(first)
    with pytest.raises(DuplicateStudentError):
        repository.add(duplicate)
    # Після винятку стан БД не змінився і репозиторієм можна користуватися далі
    assert repository.get(1) == first
    repository.add(second)
    assert repository.get(2) == second
def test_add_grade_appends_grade_and_raises_for_unknown_student(repository: StudentRepository):
    student = make_student(student_id=5, grades=[Grade("Python", 80, date(2026, 10, 10))])
    repository.add(student)
    new_grade = Grade("Бази даних", 95, date(2026, 10, 1))
    repository.add_grade(5, new_grade)
    loaded = repository.get(5)
    assert loaded.grades == [new_grade, Grade("Python", 80, date(2026, 10, 10))]
    with pytest.raises(StudentNotFoundError):
        repository.add_grade(404, new_grade)
def test_find_empty_and_whitespace_trimmed_query(repository: StudentRepository):
    s1 = make_student(1, "Анна", "Мельник")
    s2 = make_student(2, "Богдан", "Ткаченко")
    repository.add(s1)
    repository.add(s2)
    assert repository.find("") == [s1, s2]
    assert repository.find("   ") == [s1, s2]
    assert repository.find("  мельн  ") == [s1]
def test_find_case_insensitive_cyrillic(repository: StudentRepository):
    s1 = make_student(1, "Оксана", "Євтушенко")
    s2 = make_student(2, "Ігор", "Їжакевич")
    repository.add(s1)
    repository.add(s2)
    assert repository.find("євт") == [s1]
    assert repository.find("ЄВТ") == [s1]
    assert repository.find("їжак") == [s2]
    assert repository.find("ЇЖАК") == [s2]
def test_find_treats_percent_and_underscore_literally(repository: StudentRepository):
    s_normal = make_student(1, "Олег", "Коваленко")
    s_percent = make_student(2, "Марія", "Ковал%енко")
    s_underscore = make_student(3, "Петро", "Ковал_енко")
    repository.add(s_normal)
    repository.add(s_percent)
    repository.add(s_underscore)
    assert repository.find("%") == [s_percent]
    assert repository.find("_") == [s_underscore]
def test_find_sorts_by_ukrainian_alphabet_and_first_name_tiebreaker(repository: StudentRepository):
    s_g = make_student(1, "Іван", "Гнатюк")
    s_gg = make_student(2, "Іван", "Ґудзь")
    s_e = make_student(3, "Іван", "Ерстенюк")
    s_ye = make_student(4, "Іван", "Єщенко")
    s_y = make_student(5, "Іван", "Ирванець")
    s_i = make_student(6, "Іван", "Іваненко")
    s_yi = make_student(7, "Іван", "Їжак")
    s_same_last_b = make_student(8, "Богдан", "Коваль")
    s_same_last_a = make_student(9, "Андрій", "Коваль")
    for s in [s_yi, s_same_last_b, s_gg, s_ye, s_i, s_g, s_e, s_y, s_same_last_a]:
        repository.add(s)
    result = repository.find("")
    assert [s.id for s in result] == [1, 2, 3, 4, 5, 6, 7, 9, 8]