# AI4Industry Quick Solve — BTC input candidate

Text-only client. Paste replaces previous question and automatically submits one `/api/text` request by default. Disable “Tự gửi khi dán” to edit manually. Ctrl/Cmd+Enter sends, Alt+N clears. While processing, no second request is accepted. API result contains the original structured question as `parsed` when the structured parser recognizes the input. No OCR, math assist, image upload or browser-side parsing is used. Previous offline OCR/vendor assets remain in the parent image for compatibility, but are not loaded by this UI.

The browser keeps the original text (normal browser newline handling); the backend parser identifies metadata, stem and labels. Error 422 leaves the text in place. Core is queried for readiness. The client does not need a GPU, external network or JS framework.

Run `node tests/check_ui_btc.js` from the source root for a static test; `python tests/test_btc_browser.py` for Chromium DOM tests with mocked fetch. The browser test requires Playwright and Chromium, not runtime dependencies. The source is a candidate, not the previously certified frozen UI.

BTC4: Arcane full-viewport response effect, SVG sigil and bounded Canvas 2D sparks. Escape closes, paste next, toggle to disable. No artificial answer delay, no extra requests, no external fonts or assets. Reduced motion supported.

BTC4: unified obsidian/brass editor and response, static star field and orbital lines, layered sigil, moving tapered energy arcs and bounded curved sparks. No parser or backend change relative to BTC3.

BTC5: official T/F without explicit options supported; binary canonical response displayed as ĐÚNG or SAI. Astral UI otherwise unchanged.
