import pytest
from conftest import client_for
SAMPLE_STUDENT = {
    "first_name": "Тест",
    "last_name": "Доступ",
    "email": "access.check@students.example.edu",
    "group": "КН-11",
}
MATRIX = [
    # Неавтентифіковані та невідомі токени -> 401 на будь-який запит
    (None, "GET", "/api/students", None, 401),
    ("unknown-token", "GET", "/api/students", None, 401),
    (None, "GET", "/api/students/1", None, 401),
    ("unknown-token", "POST", "/api/students", SAMPLE_STUDENT, 401),
    (None, "POST", "/api/grades", {"student_id": 1, "course": "X", "score": 80}, 401),
    # Адміністратор
    ("admin-token", "GET", "/api/students", None, 200),
    ("admin-token", "GET", "/api/students/1", None, 200),
    ("admin-token", "GET", "/api/students/1/grades", None, 200),
    ("admin-token", "POST", "/api/grades", {"student_id": 1, "course": "X", "score": 80}, 403),
    # Викладач
    ("teacher-token", "GET", "/api/students", None, 200),
    ("teacher-token", "GET", "/api/students/1", None, 200),
    ("teacher-token", "GET", "/api/students/1/grades", None, 200),
    ("teacher-token", "POST", "/api/students", SAMPLE_STUDENT, 403),
    ("teacher-token", "PUT", "/api/students/1", SAMPLE_STUDENT, 403),
    ("teacher-token", "DELETE", "/api/students/1", None, 403),
    # Студент 1: власні дані (200) vs чужі дані студента 2 (403, BOLA/IDOR)
    ("student-1-token", "GET", "/api/students", None, 403),
    ("student-1-token", "GET", "/api/students/1", None, 200),
    ("student-1-token", "GET", "/api/students/1/grades", None, 200),
    ("student-1-token", "GET", "/api/students/2", None, 403),
    ("student-1-token", "GET", "/api/students/2/grades", None, 403),
    ("student-1-token", "GET", "/api/students/999999", None, 403),
    ("student-1-token", "POST", "/api/students", SAMPLE_STUDENT, 403),
    ("student-1-token", "PUT", "/api/students/1", SAMPLE_STUDENT, 403),
    ("student-1-token", "DELETE", "/api/students/1", None, 403),
    ("student-1-token", "POST", "/api/grades", {"student_id": 1, "course": "X", "score": 80}, 403),
]
@pytest.mark.parametrize(("token", "method", "path", "body", "expected"), MATRIX)
def test_access_control(base_url, token, method, path, body, expected):
    with client_for(base_url, token) as client:
        response = client.request(method, path, json=body)
        assert response.status_code == expected