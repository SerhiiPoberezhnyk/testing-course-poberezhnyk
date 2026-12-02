import itertools
import shutil
import socket
import threading
import time
from pathlib import Path
import httpx
import pytest
import uvicorn
from student_portal.api import create_app
from student_portal.storage import load_group
DATA = Path(__file__).resolve().parents[2] / "data" / "group.json"
_counter = itertools.count(1)
def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]
@pytest.fixture(scope="session")
def base_url(tmp_path_factory):
    """Запускає REST API на копії data/group.json на вільному порту."""
    data_copy = tmp_path_factory.mktemp("data") / "group.json"
    shutil.copy(DATA, data_copy)
    port = free_port()
    server = uvicorn.Server(
        uvicorn.Config(create_app(load_group(data_copy)), port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join()
def client_for(base_url: str, token: str | None) -> httpx.Client:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return httpx.Client(base_url=base_url, headers=headers, timeout=5)
@pytest.fixture
def admin(base_url):
    with client_for(base_url, "admin-token") as client:
        yield client
@pytest.fixture
def teacher(base_url):
    with client_for(base_url, "teacher-token") as client:
        yield client
@pytest.fixture
def anonymous(base_url):
    with client_for(base_url, None) as client:
        yield client
@pytest.fixture
def student_1(base_url):
    with client_for(base_url, "student-1-token") as client:
        yield client
@pytest.fixture
def student_2(base_url):
    with client_for(base_url, "student-2-token") as client:
        yield client
@pytest.fixture
def new_student():
    """Дані нового студента з унікальним email."""
    n = next(_counter)
    return {
        "first_name": "Тарас",
        "last_name": "Гнатюк",
        "email": f"t.hnatiuk.{n}@students.example.edu",
        "group": "КН-11",
    }
@pytest.fixture
def created(admin, new_student):
    """Створює студента через адміністратора і повертає його location та тіло."""
    resp = admin.post("/api/students", json=new_student)
    assert resp.status_code == 201
    location = resp.headers["Location"]
    return {"location": location, "data": resp.json(), "payload": new_student}