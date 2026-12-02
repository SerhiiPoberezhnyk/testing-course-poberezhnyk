import re
from playwright.sync_api import expect
import pytest
from .pages.login_page import LoginPage
from .pages.student_card import StudentCardPage
from .pages.students_page import StudentsPage
@pytestmark = pytest.mark.e2e
def known_defect(issue: str):
    return pytest.mark.xfail(strict=True, reason=f"відомий дефект {issue}")
def test_login_invalid_token_and_logout(page, base_url):
    login = LoginPage(page, base_url).open()
    login.login("invalid-token")
    expect(login.alert).to_have_text("Невідомий токен")
    expect(login.login_button).to_be_visible()
    login.login("admin-token")
    expect(page.get_by_text("Адміністратор")).to_be_visible()
    login.logout()
    expect(login.login_button).to_be_visible()
def test_student_role_sees_only_own_card_without_back_button(page, base_url):
    LoginPage(page, base_url).open().login("student-1-token")
    expect(page.get_by_text("Студент")).to_be_visible()
    expect(page.get_by_role("heading", name="Студенти групи")).to_have_count(0)
    expect(page.get_by_role("button", name="До списку")).to_have_count(0)
    expect(page.get_by_role("button", name="Виставити")).to_have_count(0)
def test_teacher_role_visibility_no_add_or_delete_buttons(as_teacher):
    expect(as_teacher.heading).to_be_visible()
    expect(as_teacher.add_button).to_have_count(0)
    expect(as_teacher.rows.first.get_by_role("button", name="Видалити")).to_have_count(0)
def test_students_table_values_and_total(as_admin):
    expect(as_admin.average_of("Коваль Олена")).to_have_text("92,5")
    expect(as_admin.average_of("Ткачук Софія")).to_have_text("-")
    expect(as_admin.total).to_have_text(re.compile(r"Усього:\s*\d+"))
def test_search_case_insensitive_partial_and_not_found(as_admin):
    as_admin.search_by_last_name("ковал")
    expect(as_admin.row_for("Коваль Олена")).to_be_visible()
    as_admin.search_by_last_name("неіснуючепрізвищеxyz")
    expect(as_admin.empty_search_text).to_be_visible()
def test_add_student_success_and_form_reset(as_admin, unique_email):
    before_match = re.search(r"Усього:\s*(\d+)", as_admin.total.inner_text())
    before_count = int(before_match.group(1)) if before_match else 0
    as_admin.add_student("Савченко", "Ігор", unique_email)
    expect(as_admin.status_message).to_have_text("Студента додано: Савченко Ігор")
    expect(as_admin.row_for("Савченко Ігор")).to_be_visible()
    expect(as_admin.last_name).to_have_value("")
    expect(as_admin.first_name).to_have_value("")
    expect(as_admin.email).to_have_value("")
    expect(as_admin.total).to_have_text(f"Усього: {before_count + 1}")
def test_add_student_duplicate_email_keeps_fields(as_admin, unique_email):
    as_admin.add_student("Перший", "Студент", unique_email)
    expect(as_admin.status_message).to_have_text("Студента додано: Перший Студент")
    as_admin.add_student("Другий", "Студент", unique_email.upper())
    expect(as_admin.alert_message).to_have_text("Помилка: email уже використовується")
    expect(as_admin.last_name).to_have_value("Другий")
    expect(as_admin.first_name).to_have_value("Студент")
    expect(as_admin.email).to_have_value(unique_email.upper())
def test_add_student_invalid_data_keeps_fields(as_admin):
    as_admin.add_student("", "Ігор", "bad-email")
    expect(as_admin.alert_message).to_have_text("Помилка: перевірте поля форми")
    expect(as_admin.first_name).to_have_value("Ігор")
    expect(as_admin.email).to_have_value("bad-email")
def test_delete_student_cancel_sends_no_delete_request(as_admin, page, unique_email):
    full_name = "Скасований Студент"
    as_admin.add_student("Скасований", "Студент", unique_email)
    expect(as_admin.row_for(full_name)).to_be_visible()
    delete_requests = []
    page.on(
        "request",
        lambda req: delete_requests.append(req.url) if req.method == "DELETE" else None,
    )
    msg = as_admin.delete_student(full_name, accept=False)
    assert f"Видалити студента {full_name}?" in msg
    expect(as_admin.row_for(full_name)).to_be_visible()
    assert delete_requests == []
def test_delete_student_confirm_removes_row_and_updates_total(as_admin, unique_email):
    full_name = "Видалений Студент"
    as_admin.add_student("Видалений", "Студент", unique_email)
    expect(as_admin.row_for(full_name)).to_be_visible()
    total_after_add = int(re.search(r"Усього:\s*(\d+)", as_admin.total.inner_text()).group(1))
    as_admin.delete_student(full_name, accept=True)
    expect(as_admin.status_message).to_have_text("Студента видалено")
    expect(as_admin.row_for(full_name)).to_have_count(0)
    expect(as_admin.total).to_have_text(f"Усього: {total_after_add - 1}")
def test_teacher_adds_grade_and_list_is_updated_after_returning(as_teacher, page):
    as_teacher.open_card("Коваль Олена")
    card = StudentCardPage(page)
    expect(card.heading).to_have_text("Коваль Олена")
    card.add_grade("Тестування ПЗ", 95)
    expect(card.status_message).to_have_text("Оцінку виставлено")
    expect(card.grades_table).to_contain_text("Тестування ПЗ")
    expect(card.grades_table).to_contain_text("A")
    card.go_back_to_list()
    students = StudentsPage(page).wait_loaded()
    expect(students.heading).to_be_visible()
    expect(students.average_of("Коваль Олена")).to_have_text(re.compile(r"^\d+,\d$"))
def test_teacher_invalid_grade_shows_alert(as_teacher, page):
    as_teacher.open_card("Коваль Олена")
    card = StudentCardPage(page)
    card.add_grade("Тестування ПЗ", 150)
    expect(card.alert_message).to_have_text("Помилка: бали від 0 до 100")