"""Server-side Mermaid -> PNG rendering via a long-lived headless Chromium."""

from __future__ import annotations

import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

MERMAID_JS = Path(__file__).resolve().parent.parent / "static" / "vendor" / "mermaid.min.js"

PAGE_HTML = """
<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <style>
      html, body { margin: 0; padding: 0; background: #fff; }
      #wrap { display: inline-block; background: #fff; box-sizing: content-box; }
      #wrap svg { display: block; max-width: none !important; }
    </style>
  </head>
  <body><div id="wrap"></div></body>
</html>
"""

# Renders the diagram, then grows its viewBox by `padding` on every side and
# sizes the element to match. Padding therefore lives in the SVG itself, so the
# standalone SVG and the PNG screenshot are framed identically.
RENDER_JS = """
async ({ code, padding }) => {
  const wrap = document.getElementById('wrap');
  wrap.innerHTML = '';
  const id = 'd' + (window.__n = (window.__n || 0) + 1);
  const { svg } = await mermaid.render(id, code);
  wrap.innerHTML = svg;

  const el = wrap.querySelector('svg');
  const vb = el.viewBox && el.viewBox.baseVal;
  const box = el.getBoundingClientRect();
  const x = vb && vb.width ? vb.x : 0;
  const y = vb && vb.width ? vb.y : 0;
  const w = vb && vb.width ? vb.width : box.width;
  const h = vb && vb.height ? vb.height : box.height;
  const width = w + padding * 2;
  const height = h + padding * 2;

  el.setAttribute('viewBox', [x - padding, y - padding, width, height].join(' '));
  el.setAttribute('width', width);
  el.setAttribute('height', height);
  el.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  el.style.width = width + 'px';
  el.style.height = height + 'px';
  el.style.maxWidth = 'none';

  // Opaque background so the standalone SVG matches the PNG.
  const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
  rect.setAttribute('x', x - padding);
  rect.setAttribute('y', y - padding);
  rect.setAttribute('width', width);
  rect.setAttribute('height', height);
  rect.setAttribute('fill', '#ffffff');
  el.insertBefore(rect, el.firstChild);

  return el.outerHTML;
}
"""


class MermaidRenderer:
    def __init__(self, scale: int = 2) -> None:
        self._scale = scale
        self._lock = asyncio.Lock()
        self._pw = None
        self._browser = None
        self._page = None

    async def start(self) -> None:
        self._pw = await async_playwright().start()
        self._browser = await self._pw.chromium.launch()
        context = await self._browser.new_context(
            viewport={"width": 1600, "height": 1200},
            device_scale_factor=self._scale,
        )
        self._page = await context.new_page()
        await self._page.set_content(PAGE_HTML)
        await self._page.add_script_tag(content=MERMAID_JS.read_text(encoding="utf-8"))
        await self._page.evaluate(
            "() => mermaid.initialize({ startOnLoad: false, suppressErrorRendering: true })"
        )

    async def stop(self) -> None:
        if self._browser:
            await self._browser.close()
        if self._pw:
            await self._pw.stop()

    async def render(self, code: str, padding: int, fmt: str = "png") -> bytes:
        """Return PNG or SVG bytes, or raise ValueError with the Mermaid parse error."""
        async with self._lock:
            try:
                svg = await self._page.evaluate(RENDER_JS, {"code": code, "padding": padding})
            except Exception as exc:  # mermaid throws on invalid syntax
                raise ValueError(_clean_error(str(exc))) from exc
            if fmt == "svg":
                return f'<?xml version="1.0" encoding="UTF-8"?>\n{svg}'.encode()
            return await self._page.locator("#wrap").screenshot(type="png")


def _clean_error(message: str) -> str:
    """Trim Playwright's stack-trace noise down to the Mermaid message."""
    kept: list[str] = []
    for line in message.splitlines():
        if line.strip().startswith(("at ", "Call log", "-   ")):
            break
        kept.append(line)
    text = "\n".join(kept).strip()
    prefixes = ("Page.evaluate:", "Evaluation failed:", "Error:")
    while text.startswith(prefixes):
        for prefix in prefixes:
            text = text.removeprefix(prefix).strip()
    return text[:600] or "Render failed"
