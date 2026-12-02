import re
from playwright.sync_api import Locator, Page, expect
class StudentsPage:
    """Список студентів: пошук, додавання, видалення та перехід на картку."""
    def __init__(self, page: Page) -> None:
        self.page = page
        self.heading = page.get_by_role("heading", name="Студенти групи")
        self.search = page.get_by_label("Пошук за прізвищем", exact=True)
        self.rows = page.locator("#students tr")
        self.total = page.locator("#total")
        self.empty_search_text = page.get_by_text("Нікого не знайдено")
        self.last_name = page.get_by_label("Прізвище", exact=True)
        self.first_name = page.get_by_label("Ім'я", exact=True)
        self.email = page.get_by_label("Email", exact=True)
        self.add_button = page.get_by_role("button", name="Додати студента")
        self.status_message = page.get_by_role("status")
        self.alert_message = page.get_by_role("alert")
    def wait_loaded(self) -> "StudentsPage":
        expect(self.total).to_have_text(re.compile(r"Усього:\s*\d+"))
        return self
    def row_for(self, text: str) -> Locator:
        return self.rows.filter(has_text=text)
    def average_of(self, text: str) -> Locator:
        return self.row_for(text).locator("td").nth(2)
    def search_by_last_name(self, query: str) -> None:
        self.search.fill(query)
    def add_student(self, last_name: str, first_name: str, email: str) -> None:
        self.last_name.fill(last_name)
        self.first_name.fill(first_name)
        self.email.fill(email)
        self.add_button.click()
    def delete_student(self, text: str, *, accept: bool) -> str:
        dialog_message: list[str] = []
        def _handle(dialog) -> None:
            dialog_message.append(dialog.message)
            if accept:
                dialog.accept()
            else:
                dialog.dismiss()
        self.page.once("dialog", _handle)
        self.row_for(text).get_by_role("button", name="Видалити").click()
        return dialog_message[0] if dialog_message else ""
    def open_card(self, full_name: str) -> None:
        self.row_for(full_name).get_by_role("link", name=full_name).click()