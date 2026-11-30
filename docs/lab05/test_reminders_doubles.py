from datetime import date, timedelta
from unittest.mock import create_autospec
import pytest
from student_portal.grades import Grade
from student_portal.people import Student
from student_portal.reminders import Mailer, SmtpMailer, send_debt_reminders
from student_portal.status import Status
class FakeMailer:
    def __init__(self):
        self.outbox: list[dict[str, str]] = []

    def send(self, to: str, subject: str, body: str) -> None:
        self.outbox.append({"to": to, "subject": subject, "body": body})
def test_send_debt_reminders_happy_path_with_fake_mailer():
    # Arrange
    today = date(2026, 11, 10)
    expected_deadline = (today + timedelta(days=30)).isoformat()
    debtor = Student(
        1,
        "Олена",
        "Коваль",
        [Grade("Фізика", 45), Grade("Алгебра", 52), Grade("Програмування", 88)],
        email="olena@uni.edu",
        status=Status.ACTIVE,
    )
    mailer = FakeMailer()
    # Act
    report = send_debt_reminders([debtor], mailer, today=today)
    # Assert
    assert report.sent == ["olena@uni.edu"]
    assert report.failed == []
    assert len(mailer.outbox) == 1
    msg = mailer.outbox[0]
    assert msg["to"] == "olena@uni.edu"
    assert "Академічна заборгованість" in msg["subject"]
    assert "Алгебра" in msg["body"] and "Фізика" in msg["body"]
    assert msg["body"].index("Алгебра") < msg["body"].index("Фізика")
    assert "Програмування" not in msg["body"]
    assert str(today + timedelta(days=30)) in msg["body"] or expected_deadline in msg["body"]
@pytest.mark.parametrize(
    "student",
    [
        pytest.param(
            Student(2, "Іван", "Петренко", [Grade("Python", 40)], email="ivan@uni.edu", status=Status.ON_LEAVE),
            id="on-leave",
        ),
        pytest.param(
            Student(3, "Марія", "Іваненко", [Grade("Python", 40)], email="maria@uni.edu", status=Status.EXPELLED),
            id="expelled",
        ),
        pytest.param(
            Student(4, "Петро", "Сидоренко", [Grade("Python", 40)], email="petro@uni.edu", status=Status.GRADUATED),
            id="graduated",
        ),
        pytest.param(
            Student(5, "Анна", "Мельник", [Grade("Python", 40)], email="", status=Status.ACTIVE),
            id="missing-email",
        ),
        pytest.param(
            Student(6, "Олег", "Ткаченко", [Grade("Python", 85), Grade("БД", 90)], email="oleg@uni.edu", status=Status.ACTIVE),
            id="no-fx",
        ),
    ],
)
def test_ineligible_students_do_not_receive_reminders(student):
    # Arrange
    mailer_mock = create_autospec(Mailer, instance=True)
    # Act
    report = send_debt_reminders([student], mailer_mock, today=date(2026, 11, 10))
    # Assert
    mailer_mock.send.assert_not_called()
    assert report.sent == []
    assert report.failed == []
def test_partial_failure_continues_and_records_sent_and_failed():
    # Arrange
    s1 = Student(1, "А", "Б", [Grade("Math", 30)], email="first@uni.edu", status=Status.ACTIVE)
    s2 = Student(2, "В", "Г", [Grade("Math", 35)], email="second@uni.edu", status=Status.ACTIVE)
    mailer_mock = create_autospec(Mailer, instance=True)
    mailer_mock.send.side_effect = [ConnectionError("SMTP unreachable"), None]
    # Act
    report = send_debt_reminders([s1, s2], mailer_mock, today=date(2026, 11, 10))
    # Assert
    assert mailer_mock.send.call_count == 2
    assert mailer_mock.send.call_args_list[0].kwargs.get("to") == "first@uni.edu" or (
        mailer_mock.send.call_args_list[0].args and mailer_mock.send.call_args_list[0].args[0] == "first@uni.edu"
    )
    assert "second@uni.edu" in report.sent
    assert "first@uni.edu" in report.failed
def test_smtp_mailer_with_credentials_and_starttls(mocker):
    # Arrange
    smtp_instance = mocker.MagicMock()
    smtp_cls = mocker.patch("student_portal.reminders.SMTP", return_value=smtp_instance)
    smtp_instance.__enter__.return_value = smtp_instance
    mailer = SmtpMailer(
        host="smtp.uni.edu",
        port=587,
        sender="dean@uni.edu",
        username="dean_user",
        password="secret",
    )
    # Act
    mailer.send("student@uni.edu", "Академічна заборгованість", "Текст листа")
    # Assert
    smtp_cls.assert_called_once_with("smtp.uni.edu", 587)
    smtp_instance.starttls.assert_called_once()
    smtp_instance.login.assert_called_once_with("dean_user", "secret")
    smtp_instance.send_message.assert_called_once()
def test_smtp_mailer_without_username_skips_login(mocker):
    # Arrange
    smtp_instance = mocker.MagicMock()
    mocker.patch("student_portal.reminders.SMTP", return_value=smtp_instance)
    smtp_instance.__enter__.return_value = smtp_instance
    mailer = SmtpMailer(host="smtp.uni.edu", port=587, sender="dean@uni.edu")
    # Act
    mailer.send("student@uni.edu", "Тема", "Тіло")
    # Assert
    smtp_instance.starttls.assert_called_once()
    smtp_instance.login.assert_not_called()