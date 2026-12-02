"""Характеризаційний тест: поточна поведінка transcript() перед рефакторингом."""
from datetime import date
from pathlib import Path
import pytest
from student_portal.grades import Grade
from student_portal.people import Funding, Student
from student_portal.storage import load_group
from student_portal.transcript import transcript
DATA = Path(__file__).resolve().parents[2] / "data"
D_EARLY = date(2026, 9, 10)
D_MID = date(2026, 10, 1)
D_LATE = date(2026, 11, 15)
CASES = {
    "без оцінок": ([], "КН-11", Funding.BUDGET),
    "без групи": ([Grade("Python", 95, D_MID)], "", Funding.BUDGET),
    "контракт": ([Grade("Python", 85, D_MID)], "КН-11", Funding.CONTRACT),
    "межі шкал 90-89-82-81-75-74-67-66-60-59": (
        [
            Grade("A-90", 90, D_MID),
            Grade("B-89", 89, D_MID),
            Grade("B-82", 82, D_MID),
            Grade("C-81", 81, D_MID),
            Grade("C-75", 75, D_MID),
            Grade("D-74", 74, D_MID),
            Grade("D-67", 67, D_MID),
            Grade("E-66", 66, D_MID),
            Grade("E-60", 60, D_MID),
            Grade("Fx-59", 59, D_MID),
        ],
        "КН-11",
        Funding.BUDGET,
    ),
    "перескладання різна дата": (
        [
            Grade("Python", 50, D_EARLY),
            Grade("Python", 88, D_LATE),
        ],
        "КН-11",
        Funding.BUDGET,
    ),
    "перескладання однакова дата": (
        [
            Grade("Python", 50, D_MID),
            Grade("Python", 92, D_MID),
        ],
        "КН-11",
        Funding.BUDGET,
    ),
    "порядок у списку проти дати": (
        [
            Grade("Python", 95, D_LATE),
            Grade("Python", 55, D_EARLY),
        ],
        "КН-11",
        Funding.BUDGET,
    ),
    "дисципліна без кредитів у довіднику": (
        [Grade("Філософія", 80, D_MID)],
        "КН-11",
        Funding.BUDGET,
    ),
    "округлення половина вгору 90.25": (
        [
            Grade("Python", 90, D_MID),
            Grade("Бази даних", 90, D_MID),
            Grade("Філософія", 91, D_MID),
        ],
        "КН-11",
        Funding.BUDGET,
    ),
    "кілька боргів": (
        [
            Grade("Python", 40, D_MID),
            Grade("Алгоритми", 55, D_MID),
            Grade("Бази даних", 85, D_MID),
        ],
        "КН-11",
        Funding.BUDGET,
    ),
}
@pytest.mark.parametrize("case", list(CASES))
def test_case(snapshot, case):
    grades, group_name, funding = CASES[case]
    student = Student(7, "Тарас", "Гнатюк", grades, funding=funding)
    assert transcript(student, group_name) == snapshot
@pytest.mark.parametrize("file_name", ["group.json", "stream.json"])
def test_data_file(snapshot, file_name):
    group = load_group(DATA / file_name)
    assert "\n".join(transcript(s, group.name) for s in group) == snapshot