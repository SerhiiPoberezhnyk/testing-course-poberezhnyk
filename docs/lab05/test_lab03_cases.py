from datetime import date, timedelta
import pytest
from student_portal.corrections import (
    CorrectionPeriodError,
    InvalidGradeError,
    correct_grade,
)
from student_portal.grades import Grade
from student_portal.people import Funding, Student
from student_portal.scholarship import Scholarship, scholarship
from student_portal.status import Event, Status
def known_defect(issue: str):
    return pytest.mark.xfail(strict=True, reason=f"відомий дефект {issue}")
BASE_DATE = date(2026, 10, 1)
@pytest.mark.parametrize(
    "days_offset, new_score, expected_score, expected_exc",
    [
        pytest.param(5, 75, 75, None, id="TB-EP-01"),
        pytest.param(-3, 80, None, CorrectionPeriodError, id="TB-EP-02"),
        pytest.param(20, 80, None, CorrectionPeriodError, id="TB-EP-03"),
        pytest.param(3, -5, None, InvalidGradeError, id="TB-EP-04"),
        pytest.param(3, 120, None, InvalidGradeError, id="TB-EP-05"),
        pytest.param(3, 75.5, None, InvalidGradeError, id="TB-EP-06"),
    ],
)
def test_correction_equivalence_classes(days_offset, new_score, expected_score, expected_exc):
    # Arrange
    grade = Grade("Python", 70, BASE_DATE)
    today = BASE_DATE + timedelta(days=days_offset)
    # Act & Assert
    if expected_exc is not None:
        with pytest.raises(expected_exc):
            correct_grade(grade, new_score, today=today)
        assert grade.score == 70
        assert grade.graded_on == BASE_DATE
    else:
        updated = correct_grade(grade, new_score, today=today)
        assert updated.score == expected_score
        assert updated.course == "Python"
        assert updated.graded_on == BASE_DATE
@pytest.mark.parametrize(
    "days_offset, new_score, expected_score, expected_exc",
    [
        pytest.param(-1, 80, None, CorrectionPeriodError, id="TB-BVA-01"),
        pytest.param(0, 80, 80, None, id="TB-BVA-02"),
        pytest.param(13, 80, 80, None, id="TB-BVA-03"),
        pytest.param(14, 80, 80, None, id="TB-BVA-04"),
        pytest.param(15, 80, None, CorrectionPeriodError, id="TB-BVA-05"),
        pytest.param(2, -1, None, InvalidGradeError, id="TB-BVA-06"),
        pytest.param(2, 0, 0, None, id="TB-BVA-07"),
        pytest.param(2, 100, 100, None, id="TB-BVA-08"),
        pytest.param(2, 101, None, InvalidGradeError, id="TB-BVA-09"),
    ],
)
def test_correction_boundary_values(days_offset, new_score, expected_score, expected_exc):
    # Arrange
    grade = Grade("Python", 70, BASE_DATE)
    today = BASE_DATE + timedelta(days=days_offset)
    # Act & Assert
    if expected_exc is not None:
        with pytest.raises(expected_exc):
            correct_grade(grade, new_score, today=today)
        assert grade.score == 70
    else:
        updated = correct_grade(grade, new_score, today=today)
        assert updated.score == expected_score
        assert updated.graded_on == BASE_DATE
@pytest.mark.parametrize(
    "funding, scores, expected",
    [
        pytest.param(Funding.BUDGET, [], Scholarship.NONE, id="TB-DT-01-P5"),
        pytest.param(Funding.BUDGET, [60, 70], Scholarship.NONE, id="TB-DT-02-P6"),
        pytest.param(Funding.BUDGET, [80, 84], Scholarship.REGULAR, id="TB-DT-03-P7"),
        pytest.param(Funding.BUDGET, [92, 96], Scholarship.INCREASED, id="TB-DT-04-P8"),
        pytest.param(Funding.CONTRACT, [65, 70], Scholarship.NONE, id="TB-DT-05-P10"),
        pytest.param(Funding.CONTRACT, [80, 80], Scholarship.NONE, id="TB-DT-06-P11"),
        pytest.param(Funding.CONTRACT, [95, 95], Scholarship.NONE, id="TB-DT-07-P12"),
        pytest.param(Funding.CONTRACT, [], Scholarship.NONE, id="TB-DT-08-P13"),
        pytest.param(Funding.CONTRACT, [50, 70], Scholarship.NONE, id="TB-DT-09-P14"),
        pytest.param(Funding.CONTRACT, [85, 85], Scholarship.NONE, id="TB-DT-10-P15"),
        pytest.param(Funding.CONTRACT, [92, 94], Scholarship.NONE, id="TB-DT-11-P16"),
        pytest.param(Funding.BUDGET, [74, 75], Scholarship.NONE, id="TB-DT-12-74.5"),
        pytest.param(Funding.BUDGET, [75, 75], Scholarship.REGULAR, id="TB-DT-13-75.0"),
        pytest.param(Funding.BUDGET, [89, 90], Scholarship.REGULAR, id="TB-DT-14-89.5"),
        pytest.param(Funding.BUDGET, [90, 90], Scholarship.INCREASED, id="TB-DT-15-90.0"),
    ],
)
def test_scholarship_decision_table(funding, scores, expected):
    # Arrange
    grades = [Grade(f"Course-{i}", s, BASE_DATE) for i, s in enumerate(scores, start=1)]
    student = Student(1, "Тест", "Студент", grades, funding=funding)
    # Act
    result = scholarship(student)
    # Assert
    assert result == expected
@pytest.mark.parametrize(
    "initial_status, event",
    [
        pytest.param(Status.ACTIVE, Event.RETURN, id="TB-ST-05"),
        pytest.param(Status.ACTIVE, Event.REINSTATE, id="TB-ST-06"),
        pytest.param(Status.ON_LEAVE, Event.TAKE_LEAVE, id="TB-ST-07"),
        pytest.param(Status.ON_LEAVE, Event.REINSTATE, id="TB-ST-08"),
        pytest.param(Status.ON_LEAVE, Event.GRADUATE, id="TB-ST-09"),
        pytest.param(Status.EXPELLED, Event.TAKE_LEAVE, id="TB-ST-11"),
        pytest.param(Status.EXPELLED, Event.RETURN, id="TB-ST-12"),
        pytest.param(Status.EXPELLED, Event.EXPEL, id="TB-ST-13"),
        pytest.param(Status.EXPELLED, Event.GRADUATE, id="TB-ST-14"),
        pytest.param(Status.GRADUATED, Event.TAKE_LEAVE, id="TB-ST-16"),
        pytest.param(Status.GRADUATED, Event.RETURN, id="TB-ST-17"),
        pytest.param(Status.GRADUATED, Event.EXPEL, id="TB-ST-18"),
        pytest.param(Status.GRADUATED, Event.REINSTATE, id="TB-ST-19"),
        pytest.param(Status.GRADUATED, Event.GRADUATE, id="TB-ST-20"),
    ],
)
def test_invalid_status_transitions(initial_status, event):
    # Arrange
    student = Student(1, "Тест", "Студент", [], status=initial_status)
    initial_grades_len = len(student.grades)

    # Act & Assert
    with pytest.raises(InvalidTransitionError):
        student.change_status(event)
    assert student.status == initial_status
    assert len(student.grades) == initial_grades_len