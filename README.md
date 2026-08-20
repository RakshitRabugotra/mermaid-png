# Mermaid → PNG / SVG

Paste Mermaid code, drag the padding slider, download a PNG or an SVG.

## Run

```bash
./run.sh
```

Then open http://localhost:8000. The first run installs dependencies and a headless
Chromium (~95 MB, one time).

## How it works

- **Backend** — FastAPI. Keeps one headless Chromium page alive with `mermaid.min.js`
  injected. `POST /api/render {code, padding, format}` renders the diagram and grows its
  `viewBox` by `padding` on every side. `format: "svg"` returns that SVG; `format: "png"`
  (the default) screenshots it at 2× device scale. Padding lives in the SVG itself, so
  both formats are framed identically.
  Invalid Mermaid comes back as `400 {"error": "..."}` with the parser message.
- **Frontend** — plain HTML/CSS/JS in `static/`. Debounced (250 ms) re-render on every
  keystroke or slider move; the returned PNG blob is both the preview and the PNG
  download. **SVG** re-requests the current diagram as `format: "svg"` on click.

Mermaid is vendored at `static/vendor/mermaid.min.js`, so nothing is fetched at runtime.

## Notes

- PNG output is 2× scale, so the image — padding included — is twice the slider's px.
  The SVG is 1× (and resolution-independent anyway). Change `MermaidRenderer(scale=2)`
  in [app/main.py](app/main.py) for a different PNG size.
- Background is white. For transparency, drop the `#wrap` background and the background
  `<rect>` in [app/renderer.py](app/renderer.py), and pass `omit_background=True` to
  `screenshot()`.
- The SVG embeds Mermaid's `<style>` block but not fonts — it renders with whatever
  Trebuchet MS / Verdana / Arial the viewer has, the same as any Mermaid export.
