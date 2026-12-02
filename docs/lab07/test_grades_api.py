import jsonschema
import pytest
from test_students_api import GRADE_SCHEMA
@pytest.mark.parametrize(
    "score, expected_status, expected_ects",
    [
        pytest.param(-1, 422, None, id="score-minus-1"),
        pytest.param(0, 201, "Fx", id="score-0-Fx"),
        pytest.param(1, 201, "Fx", id="score-1-Fx"),
        pytest.param(59, 201, "Fx", id="score-59-Fx"),
        pytest.param(60, 201, "E", id="score-60-E"),
        pytest.param(66, 201, "E", id="score-66-E"),
        pytest.param(67, 201, "D", id="score-67-D"),
        pytest.param(74, 201, "D", id="score-74-D"),
        pytest.param(75, 201, "C", id="score-75-C"),
        pytest.param(81, 201, "C", id="score-81-C"),
        pytest.param(82, 201, "B", id="score-82-B"),
        pytest.param(89, 201, "B", id="score-89-B"),
        pytest.param(90, 201, "A", id="score-90-A"),
        pytest.param(100, 201, "A", id="score-100-A"),
        pytest.param(101, 422, None, id="score-101"),
    ],
)
def test_post_grade_boundaries_and_ects(teacher, created, score, expected_status, expected_ects):
    sid = created["data"]["id"]
    resp = teacher.post(
        "/api/grades",
        json={"student_id": sid, "course": "Тестування ПЗ", "score": score},
    )
    assert resp.status_code == expected_status
    if expected_status == 201:
        body = resp.json()
        jsonschema.validate(instance=body, schema=GRADE_SCHEMA)
        assert body["ects"] == expected_ects
        assert body["score"] == score
@pytest.mark.parametrize(
    "payload, expected_status",
    [
        pytest.param({"student_id": 1, "course": "Math", "score": 85.5}, 422, id="float-score"),
        pytest.param({"student_id": 1, "course": "Math", "score": None}, 422, id="null-score"),
        pytest.param({"student_id": 1, "course": "", "score": 80}, 422, id="empty-course"),
        pytest.param({"student_id": 999999, "course": "Math", "score": 80}, 404, id="unknown-student"),
    ],
)
def test_post_grade_invalid_cases(teacher, payload, expected_status):
    resp = teacher.post("/api/grades", json=payload)
    assert resp.status_code == expected_status
def test_grades_list_order_and_student_average(admin, teacher, created):
    sid = created["data"]["id"]
    r1 = teacher.post("/api/grades", json={"student_id": sid, "course": "Алгоритми", "score": 80})
    r2 = teacher.post("/api/grades", json={"student_id": sid, "course": "Бази даних", "score": 90})
    assert r1.status_code == 201
    assert r2.status_code == 201
    grades_resp = admin.get(f"/api/students/{sid}/grades")
    assert grades_resp.status_code == 200
    grades = grades_resp.json()
    assert len(grades) == 2
    for g in grades:
        jsonschema.validate(instance=g, schema=GRADE_SCHEMA)
    assert [g["course"] for g in grades] == ["Алгоритми", "Бази даних"]
    student_resp = admin.get(f"/api/students/{sid}")
    assert student_resp.status_code == 200
    assert student_resp.json()["average"] == 85.0