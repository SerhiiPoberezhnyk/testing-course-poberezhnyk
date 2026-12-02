import jsonschema
import pytest
STUDENT_SCHEMA = {
    "type": "object",
    "required": ["id", "first_name", "last_name", "email", "group", "average"],
    "properties": {
        "id": {"type": "integer", "minimum": 1},
        "first_name": {"type": "string", "minLength": 1, "maxLength": 50},
        "last_name": {"type": "string", "minLength": 1, "maxLength": 50},
        "email": {"type": "string", "format": "email"},
        "group": {"type": "string"},
        "average": {"type": ["number", "null"], "minimum": 0, "maximum": 100},
    },
    "additionalProperties": False,
}
GRADE_SCHEMA = {
    "type": "object",
    "required": ["course", "score", "ects", "graded_on"],
    "properties": {
        "course": {"type": "string", "minLength": 1, "maxLength": 100},
        "score": {"type": "integer", "minimum": 0, "maximum": 100},
        "ects": {"type": "string", "enum": ["A", "B", "C", "D", "E", "Fx"]},
        "graded_on": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
    },
    "additionalProperties": False,
}
def known_defect(issue: str):
    return pytest.mark.xfail(strict=True, reason=f"відомий дефект {issue}")
def test_list_and_known_student_average(admin):
    resp = admin.get("/api/students")
    assert resp.status_code == 200
    items = resp.json()
    assert isinstance(items, list) and len(items) > 0
    for item in items:
        jsonschema.validate(instance=item, schema=STUDENT_SCHEMA)
    student_one = admin.get("/api/students/1")
    assert student_one.status_code == 200
    data = student_one.json()
    jsonschema.validate(instance=data, schema=STUDENT_SCHEMA)
    assert data["average"] == 92.5
def test_filter_by_group_and_unknown_group(admin):
    known_group_resp = admin.get("/api/students", params={"group": "КН-11"})
    assert known_group_resp.status_code == 200
    assert all(s["group"] == "КН-11" for s in known_group_resp.json())
    unknown_group_resp = admin.get("/api/students", params={"group": "НЕІСНУЮЧА-ГРУПА-99"})
    assert unknown_group_resp.status_code == 200
    assert unknown_group_resp.json() == []
def test_create_and_roundtrip(admin, created):
    body = created["data"]
    jsonschema.validate(instance=body, schema=STUDENT_SCHEMA)
    assert body["average"] is None
    assert created["location"].endswith(f"/api/students/{body['id']}")
    fetched = admin.get(created["location"])
    assert fetched.status_code == 200
    assert fetched.json() == body
@pytest.mark.parametrize(
    "mutator",
    [
        pytest.param(lambda p: p.update({"first_name": ""}), id="first-name-len-0"),
        pytest.param(lambda p: p.update({"first_name": "А"}), id="first-name-len-1"),
        pytest.param(lambda p: p.update({"first_name": "А" * 50}), id="first-name-len-50"),
        pytest.param(lambda p: p.update({"first_name": "А" * 51}), id="first-name-len-51"),
        pytest.param(lambda p: p.update({"last_name": ""}), id="last-name-len-0"),
        pytest.param(lambda p: p.update({"last_name": "Б"}), id="last-name-len-1"),
        pytest.param(lambda p: p.update({"last_name": "Б" * 50}), id="last-name-len-50"),
        pytest.param(lambda p: p.update({"last_name": "Б" * 51}), id="last-name-len-51"),
    ],
)
def test_name_length_boundaries(admin, new_student, mutator):
    payload = dict(new_student)
    mutator(payload)
    resp = admin.post("/api/students", json=payload)
    if len(payload["first_name"]) in (1, 50) and len(payload["last_name"]) in (1, 50):
        assert resp.status_code == 201
        jsonschema.validate(instance=resp.json(), schema=STUDENT_SCHEMA)
    else:
        assert resp.status_code == 422
@pytest.mark.parametrize(
    "bad_payload",
    [
        pytest.param({"email": "not-an-email"}, id="invalid-email"),
        pytest.param({"first_name": None}, id="null-first-name"),
        pytest.param({"email": None}, id="null-email"),
    ],
)
def test_invalid_field_values_return_422(admin, new_student, bad_payload):
    payload = dict(new_student)
    payload.update(bad_payload)
    resp = admin.post("/api/students", json=payload)
    assert resp.status_code == 422
def test_missing_required_field_returns_422(admin, new_student):
    payload = dict(new_student)
    del payload["email"]
    resp = admin.post("/api/students", json=payload)
    assert resp.status_code == 422
def test_email_uniqueness_case_insensitive_on_create_and_update(admin, created, new_student):
    existing_email = created["data"]["email"]
    duplicate_create = dict(new_student)
    duplicate_create["email"] = existing_email.upper()
    resp_dup = admin.post("/api/students", json=duplicate_create)
    assert resp_dup.status_code == 409
    # Збереження студента зі своїм власним email дозволено
    own_update = {
        "first_name": "Оновлений",
        "last_name": created["data"]["last_name"],
        "email": existing_email,
        "group": created["data"]["group"],
    }
    resp_same = admin.put(f"/api/students/{created['data']['id']}", json=own_update)
    assert resp_same.status_code == 200
    assert resp_same.json()["first_name"] == "Оновлений"
def test_update_delete_and_not_found(admin, created):
    sid = created["data"]["id"]
    updated_payload = {
        "first_name": "Марія",
        "last_name": "Коваленко",
        "email": created["data"]["email"],
        "group": "КН-12",
    }
    put_resp = admin.put(f"/api/students/{sid}", json=updated_payload)
    assert put_resp.status_code == 200
    assert put_resp.json()["group"] == "КН-12"
    get_after_put = admin.get(f"/api/students/{sid}")
    assert get_after_put.status_code == 200
    assert get_after_put.json()["first_name"] == "Марія"
    del_resp = admin.delete(f"/api/students/{sid}")
    assert del_resp.status_code == 204
    assert del_resp.content == b""
    get_after_del = admin.get(f"/api/students/{sid}")
    assert get_after_del.status_code == 404
    assert admin.put("/api/students/999999", json=updated_payload).status_code == 404
    assert admin.delete("/api/students/999999").status_code == 404