from playwright.sync_api import Page
class StudentCardPage:
    """Картка студента та форма виставлення нової оцінки."""
    def __init__(self, page: Page) -> None:
        self.page = page
        self.heading = page.locator("h1, h2").first
        self.back_button = page.get_by_role("button", name="До списку")
        self.grades_table = page.locator("table")
        self.course_input = page.get_by_label("Дисципліна", exact=True)
        self.score_input = page.get_by_label("Бали", exact=True)
        self.submit_grade_button = page.get_by_role("button", name="Виставити")
        self.status_message = page.get_by_role("status")
        self.alert_message = page.get_by_role("alert")
    def add_grade(self, course: str, score: str | int) -> None:
        self.course_input.fill(course)
        self.score_input.fill(str(score))
        self.submit_grade_button.click()
    def go_back_to_list(self) -> None:
        self.back_button.click()