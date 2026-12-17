# Report Print browser checks, 17 December 2026

Chromium 151.0.7922.34 passed the same offline checks for [3.6.2](../../theme.css) and [3.6.3](../../next-release/theme.css) at 720 and 390 CSS pixels wide. The narrow fixture adds Obsidian's `.is-mobile` class. The test supplies a minimal host layout, markup and variable consumers. It does not run Obsidian, access a vault or emulate a particular device.

## Screenshots

The [desktop sheet](desktop.webp) and [mobile sheet](mobile.webp) each show ten 3.6.3 browser captures. Read each row from left to right.

| Row | Left | Right |
| --- | --- | --- |
| 1 | Dark report with keyboard focus on Register | Dark register after following the link |
| 2 | Dark editor with selected text | Light report with keyboard focus |
| 3 | Light register | Light editor with selected text |
| 4 | Dark menu with hover and focus | Light appearance dialog with hover and focus |
| 5 | Print media from dark mode | Wrapped code and chart in print media |

The menu and dialog buttons are focus and hover targets only. The final row shows print CSS in a viewport. The separate PDF checks use Chromium's print engine.

## Reproduce

Run the [browser test](../../tests/browser_theme.py) from the repository root with Python and Playwright Chromium installed.

```text
python -m pip install playwright pillow pypdf
python -m playwright install chromium
python -B tests/browser_theme.py
```

To regenerate the sheets, append an existing output directory to the last command. The test reuses the synthetic [register, code and chart](../ui-qa-2026-11-24/fixtures/). It switches screen modes, follows an internal anchor, checks and clears a checkbox, edits and selects text, and checks focus, hover, bullet colour, alternating rows and editor padding. External links are styled without opening them.

For both base modes, the test checks print colours, heading and row break rules, code width and chart loading. It reads in-memory PDFs to verify the long-line ending on A4 and the table header on every landscape Letter page. Each Letter register spanned two pages and retained all 42 IDs once in order.

Native Appearance, vault installation, editor modes and Export to PDF controls were outside this fixture. See the [earlier Windows session](../ui-qa-2026-11-24/README.md) for native 3.6.2 coverage.
