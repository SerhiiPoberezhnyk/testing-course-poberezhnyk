from datetime import date
import pytest
from student_portal.course_report import CourseReport, course_report, final_grade, format_report
from student_portal.grades import Grade
from student_portal.people import Student
def known_defect(issue: str):
    return pytest.mark.xfail(strict=True, reason=f"відомий дефект {issue}")
def test_empty_course_report_and_formatting():
    report = course_report([], "Python")
    assert report == CourseReport(course="Python")
    assert report.graded == 0
    assert report.average is None
    assert report.pass_rate is None
    assert report.distribution == {}
    assert report.debtors == []
    assert format_report(report) == "Дисципліна: Python\nОцінок немає"
def test_retakes_select_latest_date_and_later_added_on_same_date():
    s = Student(
        1,
        "Олена",
        "Коваль",
        [
            Grade("Алгоритми", 50, date(2026, 5, 10)),
            Grade("Алгоритми", 75, date(2026, 5, 15)),
            Grade("Алгоритми", 65, date(2026, 5, 15)),
            Grade("Інша", 100, date(2026, 5, 20)),
        ],
    )
    assert final_grade(s, "Алгоритми") == 65
@pytest.mark.parametrize(
    "scores, expected_pass_rate, expected_dist",
    [
        pytest.param([80, 90, 100], 100, {"A": 1, "B": 1}, id="all-passed"),
        pytest.param([59, 60], 50, {"E": 1, "Fx": 1}, id="half-passed-boundary-59-60"),
        pytest.param([40, 50, 80], 66, {"B": 1, "Fx": 2}, id="two-of-three-truncated-to-66"),
    ],
)
def test_pass_rate_and_distribution_order(scores, expected_pass_rate, expected_dist):
    students = [
        Student(idx, f"Ім'я{idx}", f"Прізвище{idx}", [Grade("Python", sc, date(2026, 6, 1))])
        for idx, sc in enumerate(scores, start=1)
    ]
    report = course_report(students, "Python")
    assert report.graded == len(scores)
    assert report.pass_rate == expected_pass_rate
    assert list(report.distribution.keys()) == sorted(
        report.distribution.keys(),
        key=lambda k: ["A", "B", "C", "D", "E", "Fx"].index(k),
    )
    for k, v in expected_dist.items():
        assert report.distribution.get(k) == v
def test_debtors_ordered_by_student_id_and_formatted_text():
    s1 = Student(1, "Олена", "Коваль", [Grade("Python", 95, date(2026, 6, 1))])
    s2 = Student(2, "Іван", "Петренко", [Grade("Python", 45, date(2026, 6, 1))])
    s3 = Student(3, "Марія", "Іваненко", [Grade("Python", 75, date(2026, 6, 1))])
    s4 = Student(4, "Андрій", "Сидоренко", [Grade("Python", 30, date(2026, 6, 1))])
    report = course_report([s3, s4, s1, s2], "Python")
    assert report.debtors == ["Петренко Іван", "Сидоренко Андрій"]
    text = format_report(report)
    assert "Дисципліна: Python" in text
    assert "Боржники: Петренко Іван, Сидоренко Андрій" in text