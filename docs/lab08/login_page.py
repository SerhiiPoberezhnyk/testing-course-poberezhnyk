from playwright.sync_api import Page, expect
class LoginPage:
    """Сторінка входу у вебінтерфейс (/)."""
    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url
        self.token_input = page.get_by_label("Токен")
        self.login_button = page.get_by_role("button", name="Увійти")
        self.logout_button = page.get_by_role("button", name="Вийти")
        self.role_badge = page.locator("header, nav, .role").first
        self.alert = page.get_by_role("alert")
    def open(self) -> "LoginPage":
        self.page.goto(f"{self.base_url}/")
        return self
    def login(self, token: str) -> None:
        self.token_input.fill(token)
        self.login_button.click()
    def logout(self) -> None:
        self.logout_button.click()
        expect(self.login_button).to_be_visible()