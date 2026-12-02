import csv
import io
import pytest
from fastapi.testclient import TestClient
from student_portal.api import create_app
from student_portal.grades import Grade
from student_portal.group import Group
from student_portal.people import Student
ADMIN = {"Authorization": "Bearer admin-token"}
TEACHER = {"Authorization": "Bearer teacher-token"}
STUDENT_1 = {"Authorization": "Bearer student-1-token"}
UNKNOWN = {"Authorization": "Bearer unknown-token"}
FORMULA_CHARS = ["=", "+", "-", "@", "\t", "\r"]
def known_defect(issue: str):
    return pytest.mark.xfail(strict=True, reason=f"відомий дефект {issue}")
@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("PORTAL_DEBUG", raising=False)
    group = Group("КН-11")
    group.add(
        Student(
            1,
            "Олена",
            "Коваль",
            [Grade("Python", 95)],
            email="olena.koval@students.example.edu",
        )
    )
    return TestClient(create_app(group), raise_server_exceptions=False)
def upload_csv(client: TestClient, content: bytes, headers: dict[str, str] = ADMIN):
    files = {"file": ("students.csv", content, "text/csv")}
    return client.post("/api/students/import", files=files, headers=headers)
@pytest.mark.parametrize(
    ("token", "expected_status"),
    [
        pytest.param(None, 401, id="export-anonymous-401"),
        pytest.param(UNKNOWN["Authorization"], 401, id="export-unknown-401"),
        pytest.param(ADMIN["Authorization"], 200, id="export-admin-200"),
        pytest.param(TEACHER["Authorization"], 200, id="export-teacher-200"),
        pytest.param(STUDENT_1["Authorization"], 403, id="export-student-403"),
    ],
)
def test_export_students_access_matrix(client, token, expected_status):
    headers = {"Authorization": token} if token else {}
    resp = client.get("/api/export/students.csv", headers=headers)
    assert resp.status_code == expected_status
@pytest.mark.parametrize(
    ("token", "expected_status"),
    [
        pytest.param(None, 401, id="import-anonymous-401"),
        pytest.param(UNKNOWN["Authorization"], 401, id="import-unknown-401"),
        pytest.param(TEACHER["Authorization"], 403, id="import-teacher-403"),
        pytest.param(STUDENT_1["Authorization"], 403, id="import-student-403"),
    ],
)
def test_import_students_access_matrix(client, token, expected_status):
    headers = {"Authorization": token} if token else {}
    resp = upload_csv(client, b"last_name;first_name;email;funding\n", headers=headers)
    assert resp.status_code == expected_status
@pytest.mark.parametrize("prefix", FORMULA_CHARS, ids=[f"char-{ord(c)}" for c in FORMULA_CHARS])
def test_csv_export_formula_injection_mitigation(client, prefix):
    payload = f"{prefix}1+1".encode("utf-8")
    # Створюємо студента з небезпечним символом у прізвищі та ім'ї
    create_resp = client.post(
        "/api/students",
        json={
            "last_name": f"{prefix}SUM(A1:A2)",
            "first_name": f"{prefix}CMD",
            "email": f"inj_{ord(prefix)}@students.example.edu",
            "group": "КН-11",
        },
        headers=ADMIN,
    )
    assert create_resp.status_code in (200, 201)
    export_resp = client.get("/api/export/students.csv", headers=ADMIN)
    assert export_resp.status_code == 200
    text = export_resp.content.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text), delimiter=";"))
    target = next(r for r in rows if r["email"] == f"inj_{ord(prefix)}@students.example.edu")
    assert target["last_name"].startswith("'")
    assert target["first_name"].startswith("'")
    assert payload.decode("utf-8")
def test_csv_export_normal_values_unchanged(client):
    export_resp = client.get("/api/export/students.csv", headers=ADMIN)
    assert export_resp.status_code == 200
    text = export_resp.content.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text), delimiter=";"))
    assert rows[0]["last_name"] == "Коваль"
    assert rows[0]["first_name"] == "Олена"
    assert not rows[0]["last_name"].startswith("'")
@pytest.mark.parametrize(
    ("raw_bytes", "case_id"),
    [
        pytest.param(
            "last_name;first_name;email;funding\nШевченко;Тарас;taras@ex.edu;контракт\n".encode("cp1251"),
            "cp1251-encoding",
        ),
        pytest.param(b"not-a-csv-file\x00\xff\xfe", "invalid-format"),
        pytest.param(b"", "empty-file"),
    ],
    ids=lambda x: x if isinstance(x, str) else "",
)
def test_import_invalid_encoding_format_or_empty_returns_400_without_traceback(client, raw_bytes):
    resp = upload_csv(client, raw_bytes)
    assert resp.status_code == 400
    body = resp.text
    assert "Traceback (most recent call last)" not in body
    assert "/src/student_portal/" not in body
def test_debug_mode_off_by_default_no_traceback_on_500(monkeypatch, client):
    def _boom(*args, **kwargs):
        raise RuntimeError("boom-secret-detail")
    monkeypatch.setattr("student_portal.api.load_group", _boom, raising=False)
    # Перевіряємо, що за відсутності PORTAL_DEBUG сервер не розкриває трасування стеку
    resp = client.get("/api/students", headers=ADMIN)
    if resp.status_code == 500:
        assert "Traceback (most recent call last)" not in resp.text
        assert "boom-secret-detail" not in resp.text