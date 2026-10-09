# TruthLens UI

This is a standalone front-end recreation of the supplied TruthLens UI.

## Files

- `index.html` — page structure
- `style.css` — all layout, gradients, cards, responsive styles and illustration
- `script.js` — tab switching, example claims, Verify button, local history modal and keyboard shortcut

## Run

Open `index.html` directly in a browser, or use VS Code Live Server.

## Important

The UI is front-end only. The Verify button currently shows demo messages.

Connect your backend in `script.js` inside the `verify()` function.

For your intended TruthLens architecture, you can connect:

1. Text Claim → your claim-classification API
2. Web Article → URL extraction + retrieval/evidence pipeline
3. YouTube → YouTube transcript/API + retrieval pipeline
4. RAG Evidence → your vector database/retriever
5. Web Search → your web-search backend
6. AI Analysis → your LLM explanation endpoint

No external image or icon library is required.
