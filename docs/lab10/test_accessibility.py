from pathlib import Path
import pytest
from playwright.sync_api import Page, expect
pytestmark = pytest.mark.e2e
AXE_JS = Path(__file__).with_name("axe.min.js")
WCAG_AA = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]
def log_in(page: Page, base_url: str, token: str) -> None:
    page.goto(base_url)
    page.get_by_label("Токен").fill(token)
    page.get_by_role("button", name="Увійти").click()
def axe_violations(page: Page) -> list[dict]:
    page.add_script_tag(content=AXE_JS.read_text(encoding="utf-8"))
    result = page.evaluate(
        """(tags) => axe.run({ runOnly: tags })""",
        WCAG_AA,
    )
    return [
        {
            "id": v["id"],
            "impact": v["impact"],
            "nodes": len(v["nodes"]),
        }
        for v in result["violations"]
    ]
def test_login_view_has_no_violations(page: Page, base_url):
    page.goto(base_url)
    assert axe_violations(page) == []
def test_admin_list_view_has_no_violations(page: Page, base_url):
    log_in(page, base_url, "admin-token")
    expect(page.get_by_role("heading", name="Студенти групи")).to_be_visible()
    assert axe_violations(page) == []
def test_teacher_list_view_has_no_violations(page: Page, base_url):
    log_in(page, base_url, "teacher-token")
    expect(page.get_by_role("heading", name="Студенти групи")).to_be_visible()
    assert axe_violations(page) == []
@pytest.mark.parametrize(
    "token",
    [
        pytest.param("admin-token", id="admin-card"),
        pytest.param("teacher-token", id="teacher-card"),
        pytest.param("student-1-token", id="student-card"),
    ],
)
def test_student_card_view_has_no_violations_for_role(page: Page, base_url, token):
    log_in(page, base_url, token)
    if token != "student-1-token":
        expect(page.get_by_role("heading", name="Студенти групи")).to_be_visible()
        page.locator("#students tr a").first.click()
    expect(page.locator("h1, h2").first).to_be_visible()
    assert axe_violations(page) == []
def test_keyboard_tab_focus_advances_on_login_page(page: Page, base_url):
    page.goto(base_url)
    token_input = page.get_by_label("Токен")
    token_input.focus()
    assert page.evaluate("document.activeElement.tagName") == "INPUT"
    page.keyboard.press("Tab")
    active_tag = page.evaluate("document.activeElement.tagName")
    assert active_tag in ("BUTTON", "INPUT", "A")