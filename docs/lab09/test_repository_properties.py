from datetime import date
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from student_portal.grades import Grade
from student_portal.people import Funding, Student
from student_portal.repository import StudentRepository
from student_portal.status import Status
@pytestmark = pytest.mark.integration
per_example = settings(
    suppress_health_check=[HealthCheck.function_scoped_fixture],
    deadline=None,
)
# Без NUL-символу (\x00), який PostgreSQL TEXT не підтримує
pg_text = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\x00"),
    min_size=1,
    max_size=30,
)
grades_st = st.builds(
    Grade,
    course=pg_text,
    score=st.integers(min_value=0, max_value=100),
    graded_on=st.dates(min_value=date(2020, 1, 1), max_value=date(2030, 12, 31)),
)
sorted_grades_st = st.lists(grades_st, max_size=5).map(
    lambda gs: sorted(gs, key=lambda g: g.graded_on)
)
students_st = st.builds(
    Student,
    id=st.integers(min_value=1, max_value=1_000_000),
    first_name=pg_text,
    last_name=pg_text,
    grades=sorted_grades_st,
    email=st.emails(),
    funding=st.sampled_from(Funding),
    status=st.sampled_from(Status),
)
@per_example
@given(student=students_st)
def test_student_survives_round_trip(repository: StudentRepository, student: Student):
    with repository.connection.transaction(force_rollback=True):
        repository.add(student)
        loaded = repository.get(student.id)
        assert loaded == student
@per_example
@given(
    students=st.lists(students_st, min_size=0, max_size=8, unique_by=lambda s: s.id),
    query=st.text(
        alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\x00"),
        max_size=10,
    ),
)
def test_find_matches_python_reference_set(
    repository: StudentRepository, students: list[Student], query: str
):
    with repository.connection.transaction(force_rollback=True):
        for s in students:
            repository.add(s)
        actual = repository.find(query)
        normalized = query.strip().lower()
        expected_ids = {
            s.id for s in students if normalized in s.last_name.lower()
        }
        assert {s.id for s in actual} == expected_ids