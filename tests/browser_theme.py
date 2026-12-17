"""Offline Chromium checks for both Report Print packages. Run from repository root."""

import base64
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

FIXTURES = Path("docs/ui-qa-2026-11-24/fixtures")
REGISTER = (FIXTURES / "Quarterly register.md").read_text(encoding="utf8")
ROWS = re.findall(r"^\| (QA-\d+) \| (.*?) \| .*? \| (.*?) \|", REGISTER, re.MULTILINE)
CHART = base64.b64encode((FIXTURES / "Capacity chart.png").read_bytes()).decode()
CODE = (FIXTURES / "Operations report.md").read_text(encoding="utf8").split("~~~")[1].strip()

# Only the host layout and variable consumers are simulated.
HOST = """
<style>
body { margin: 0; background: var(--background-primary); color: var(--text-normal);
       font: 16px/1.45 Arial }
main { padding: 18px }
h1,h2 { font-size: 23px; margin: 0 0 12px }
a { color: var(--link-color) }
.external { color: var(--link-external-color) }
.callout,button { background: var(--background-secondary); padding: 10px }
button { color: inherit; font: inherit; border: 1px solid var(--background-modifier-border) }
button:hover { background: var(--background-modifier-hover) }
.callout-title { font-weight: bold }
table { width: 100%; border-collapse: collapse; font-size: 14px }
th,td { padding: 6px; text-align: left; border: 1px solid var(--background-modifier-border) }
pre { background: var(--code-background); color: var(--code-normal); padding: 10px; overflow: auto }
.list-bullet::after { content: ""; display: inline-block; width: 7px; height: 7px; border-radius: 50% }
::selection { background: var(--text-selection) }
img { width: 100% }
</style>
"""
REPORT = """
<h1>Operations report</h1>
<div class="callout"><div class="callout-title">Review due</div>Confirm the inventory totals.</div>
<p><a href="#register">Register</a> &middot; <a class="external" href="https://example.org">Reference</a></p>
<div><span class="list-bullet"></span> Survey complete</div>
<label><input type="checkbox"> Approve counts</label>
"""
TABLE = (
    '<h2 id="register">Quarterly register</h2><table><thead><tr><th>ID</th><th>Team</th><th>Owner</th></tr></thead><tbody>'
    + "".join(
        f"<tr><td>{key}</td><td>{team}</td><td>{owner}</td></tr>" for key, team, owner in ROWS
    )
    + "</tbody></table>"
)
EDITOR = """
<div class="markdown-source-view mod-cm6"><div class="cm-contentContainer">
<div class="cm-content" contenteditable="true"><h2>Fieldwork</h2>
<span class="list-bullet"></span> Review field notes</div></div></div>
"""


def exercise(browser, source, mobile, output):
    width = 390 if mobile else 720
    page = browser.new_page(viewport={"width": width, "height": 360}, offline=True)
    css = (source / "theme.css").read_text()
    version = json.loads((source / "manifest.json").read_text())["version"]
    assert version in css.splitlines()[0] and len(ROWS) == 42
    shots = []

    def show(content, mode="dark", medium="screen", host="workspace-leaf-content"):
        page.emulate_media(media=medium)
        classes = "theme-" + mode + (" is-mobile" if mobile else "")
        page.set_content(
            f'{HOST}<style>{css}</style><body class="{classes}"><main class="{host}"><article class="markdown-rendered">{content}</article></main>'
        )
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    def style(selector, prop, pseudo=None):
        return page.locator(selector).first.evaluate(
            "(el, args) => getComputedStyle(el, args[1])[args[0]]", [prop, pseudo]
        )

    def capture():
        if output:
            shots.append(Image.open(io.BytesIO(page.screenshot())).convert("RGB"))

    for mode, bg in [("dark", "rgb(24, 34, 46)"), ("light", "rgb(255, 255, 255)")]:
        show(REPORT + TABLE, mode)
        assert style("body", "backgroundColor") == bg
        bullet = "rgb(190, 205, 221)" if mode == "dark" else "rgb(62, 84, 105)"
        assert style(".list-bullet", "backgroundColor", "::after") == bullet
        page.keyboard.press("Tab")
        assert style("a", "outlineWidth") == "2px"
        capture()
        page.locator("input").check()
        page.locator("input").uncheck()
        page.locator("a").first.click()
        page.wait_for_function("location.hash === '#register'")
        assert (
            style("tbody tr:nth-child(2)", "backgroundColor")
            == style("th", "backgroundColor")
            != style("tbody tr", "backgroundColor")
        )
        assert page.locator("#register").bounding_box()["y"] < 24
        capture()
        page.evaluate("history.replaceState(null,'','about:blank')")
        show(EDITOR, mode)
        assert style(".cm-content", "paddingInlineStart") == ("8px" if mobile else "0px")
        page.locator(".cm-content").press("End")
        page.keyboard.type(" draft")
        page.keyboard.press("Shift+Home")
        assert "draft" in page.evaluate("getSelection().toString()")
        assert style(".list-bullet", "backgroundColor", "::after") == bullet
        capture()

    for host, title in [("menu", "Note options"), ("modal", "Appearance")]:
        actions = "Reading view" if host == "menu" else "Report Print"
        show(
            f"<h2>{title}</h2><button>{actions}</button> <button>Close</button>",
            "dark" if host == "menu" else "light",
            host=host,
        )
        page.keyboard.press("Tab")
        page.keyboard.press("Tab")
        assert style(":focus-visible", "outlineStyle") == "solid"
        assert style(":focus-visible", "outlineOffset") == "-2px"
        page.mouse.move(0, 0)
        before = style("button", "backgroundColor")
        page.locator("button").first.hover()
        assert style("button", "backgroundColor") != before
        capture()

    for mode in ("light", "dark"):
        show(REPORT + f"<pre>{CODE}</pre><img src='data:image/png;base64,{CHART}'>", mode, "print")
        assert style("body", "backgroundColor") == "rgb(255, 255, 255)"
        assert style(".callout-title", "color") == "rgb(24, 39, 53)"
        assert style("a", "color") == "rgb(28, 75, 120)"
        assert style(".external", "color") == "rgb(28, 96, 75)"
        assert style("h1", "breakAfter").startswith("avoid")
        assert page.locator("pre").evaluate("el => el.scrollWidth <= el.clientWidth")
        assert page.locator("img").evaluate("el => el.naturalWidth > 0")
        if mode == "dark":
            capture()
            page.locator("img").scroll_into_view_if_needed()
            capture()
        pdf = PdfReader(io.BytesIO(page.pdf(format="A4")))
        assert "END_OF_LONG_LINE" in "".join(p.extract_text() for p in pdf.pages)
        show(TABLE, mode, "print")
        assert style("tr", "breakInside").startswith("avoid")
        pdf = PdfReader(io.BytesIO(page.pdf(format="Letter", landscape=True)))
        pages = [p.extract_text() for p in pdf.pages]
        assert len(pages) > 1 and all("Owner" in p for p in pages)
        assert re.findall(r"QA-\d+", "".join(pages)) == [row[0] for row in ROWS]
    page.close()
    layout = "mobile" if mobile else "desktop"
    if output:
        assert len(shots) == 10
        sheet = Image.new("RGB", (2 * (width + 4), 5 * 364), "#888888")
        for i, shot in enumerate(shots):
            sheet.paste(shot, (i % 2 * (width + 4), i // 2 * 364))
        sheet.save(output / f"{layout}.webp", quality=88)
    print(version, layout, "passed", len(pages), "Letter pages")


if __name__ == "__main__":
    with sync_playwright() as pw:
        chromium = pw.chromium.launch()
        print("Chromium", chromium.version)
        for package in [Path("."), Path("next-release")]:
            for narrow in (False, True):
                destination = (
                    Path(sys.argv[1]) if len(sys.argv) > 1 and package != Path(".") else None
                )
                exercise(chromium, package, narrow, destination)
        chromium.close()
