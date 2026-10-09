# TruthLens UI

Front-end for TruthLens: verify text claims or YouTube videos against trusted sources, live web search and AI analysis.

## Files

- `index.html` - page structure
- `style.css` - layout, gradients, cards, drawer and responsive styles
- `script.js` - mode tabs, examples, verify flow, results drawer, local history

## Run

Open `index.html` in a browser (or use VS Code Live Server). Start the backend first.

## Backend

The UI calls a real API (default `http://127.0.0.1:8000`):

- `POST /verify` with `{ "claim": "..." }`
- `POST /verify-video` with `{ "url": "..." }`

To change the server, add this before `script.js` in `index.html`:

```html
<script>window.TRUTHLENS_API_BASE = "https://your-server.example.com";</script>
```

## Notes

- Enter or Ctrl+Enter submits. Escape closes the drawer and history.
- All server-provided text is HTML-escaped and only http(s) links are rendered.
- History is stored in this browser's localStorage (last 20 checks).