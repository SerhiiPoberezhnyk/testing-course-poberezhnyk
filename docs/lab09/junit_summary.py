"""Підсумок звітів JUnit XML у Markdown для сторінки запуску GitHub Actions.
Використання:
    python scripts/junit_summary.py reports/junit-*.xml >> "$GITHUB_STEP_SUMMARY"
"""
from collections import Counter
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
def outcome(case: ET.Element) -> tuple[str, str]:
    """Повертає (результат, перший рядок повідомлення про відмову)."""
    for child in case:
        if child.tag in ("failure", "error"):
            msg = child.get("message", "").strip().partition("\n")[0]
            return child.tag, msg
        if child.tag == "skipped":
            kind = "xfail" if child.get("type") == "pytest.xfail" else "skipped"
            return kind, ""
    return "passed", ""
def main(paths: list[str]) -> None:
    print("| Набір | Пройшло | Впало | Помилки | xfail | Пропущено | Час, с |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    failed: list[str] = []
    for raw_path in paths:
        path = Path(raw_path)
        root = ET.parse(path).getroot()
        suite = root if root.tag == "testsuite" else root.find("testsuite")
        if suite is None:
            continue
        counts: Counter[str] = Counter()
        for case in suite.iter("testcase"):
            result, message = outcome(case)
            counts[result] += 1
            if result in ("failure", "error"):
                failed.append(f"`{case.get('classname')}.{case.get('name')}`: {message}")
        elapsed = float(suite.get("time", 0) or 0)
        print(
            f"| {path.stem} | {counts['passed']} | {counts['failure']} "
            f"| {counts['error']} | {counts['xfail']} | {counts['skipped']} "
            f"| {elapsed:.1f} |"
        )
    if failed:
        print("\n**Відмови:**\n")
        print("\n".join(f"- {line}" for line in failed))
if __name__ == "__main__":
    main(sys.argv[1:])