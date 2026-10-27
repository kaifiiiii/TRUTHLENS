# Veriqo

Veriqo checks a claim, or the claims made in a YouTube video, against retrieved evidence and explains what that evidence says, with sources.

> **Naming note:** the project was previously called TruthLens. Until the rename is finished across the codebase, some files, comments or the browser storage key (`truthlens-history`) may still use the old name.

## Overview

A plain text classifier can only learn writing patterns, and a plain chatbot can invent facts and sources. Veriqo combines three independent layers and shows each result separately:

1. **Classifier:** a TF-IDF + Logistic Regression model gives a fast statistical verdict (Likely True / Likely False / Uncertain) with a confidence score. It is treated as a weak signal, not as an authority.
2. **Evidence retrieval:** the claim is embedded and searched against a small curated knowledge base (ChromaDB), and a live web search (Tavily) is run in parallel. Each result is tagged `curated` or `live_search`.
3. **Grounded explanation:** an LLM (via the Groq API) is instructed to judge the claim using only the supplied evidence, cite the sources it used, and answer "Insufficient Evidence" or "Conflicting Evidence" when appropriate.

It is intended for students, researchers and curious readers who want to see the evidence behind a claim instead of a bare true/false label. It does not claim to establish absolute truth.

## Key Features

- Text claim verification through `POST /verify`.
- YouTube verification through `POST /verify-video`: fetches the transcript, extracts up to 8 checkable claims with the LLM, then verifies each claim.
- ML classifier with probability output and an uncertainty band (about 0.40 to 0.60 returns "Uncertain").
- Curated evidence base of 20 documents stored in ChromaDB with source metadata, searched by semantic similarity (`all-MiniLM-L6-v2`, 384-dimension embeddings).
- Live web search (Tavily) merged with curated evidence, with trust level labelled for the LLM.
- Grounded verdicts: `Supported`, `Contradicted`, `Insufficient Evidence`, `Conflicting Evidence`, `Not a Factual Claim`.
- Self-consistency check: two LLM samples run in parallel and the majority verdict is used.
- Input checks in the UI: empty input, links pasted into text mode, and links from platforms the project does not support.
- Browser-side history of past checks (localStorage, per browser).
- Frontend served by the same FastAPI app (see [Running the Application](#running-the-application)).

## Tech Stack

| Area | Technologies |
|---|---|
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| ML | scikit-learn (TF-IDF, Logistic Regression), pandas, NumPy, joblib |
| Retrieval | Sentence Transformers (`all-MiniLM-L6-v2`), PyTorch, ChromaDB |
| LLM and search | Groq API (model `openai/gpt-oss-20b`), Tavily API |
| Video | youtube-transcript-api |
| Frontend | HTML, CSS, vanilla JavaScript, `localStorage` |
| Tools | Git, python-dotenv |

## System Architecture

```mermaid
flowchart LR
    U[User] --> F[Frontend: HTML / CSS / JS]
    F -->|POST /verify| B[FastAPI backend]
    F -->|POST /verify-video| B
    B --> T[video/transcript.py<br/>video/claim_extractor.py]
    T --> B
    B --> C[ml/predict.py<br/>TF-IDF + Logistic Regression]
    B --> M[rag/merge.py]
    M --> R[rag/retriever.py<br/>ChromaDB + Sentence Transformers]
    M --> S[rag/live_search.py<br/>Tavily]
    B --> L[llm/explain.py<br/>Groq LLM, 2-sample vote]
    L --> B
    B --> F
```

For a text claim, the backend runs the classifier, retrieves curated and live evidence, then asks the LLM for a grounded verdict. For a video, it first fetches the transcript and extracts claims, then repeats that process for each claim. If one claim fails, the others still return.

## Project Structure

```text
misinformation-detector/
├── backend/
│   └── main.py              # FastAPI app: /verify, /verify-video, serves the frontend
├── frontend/
│   ├── index.html
│   ├── style.css
│   ├── script.js            # UI logic, API calls, history
│   └── logos/               # source logos used in the Trusted Sources section
├── ml/
│   ├── train.py             # trains and saves the classifier
│   ├── predict.py           # verdict + confidence used by the API
│   ├── build_vector_db.py   # embeds evidence.json into ChromaDB
│   └── model/               # saved model and vectorizer (.pkl, see note below)
├── rag/
│   ├── retriever.py         # curated evidence search (ChromaDB)
│   ├── live_search.py       # live web search (Tavily)
│   └── merge.py             # combines curated and live evidence
├── llm/
│   └── explain.py           # grounding prompt, JSON output, majority vote
├── video/
│   ├── transcript.py        # YouTube transcript extraction
│   └── claim_extractor.py   # LLM-based claim extraction
├── data/
│   ├── raw/                 # Fake.csv, True.csv (downloaded from Kaggle, not committed)
│   ├── processed/           # news_dataset.csv (generated)
│   └── evidence/            # evidence.json and chroma_db/
├── notebooks/
│   ├── 01_explore_data.py
│   └── 02_clean_data.py
├── tests/                   # present but contains no automated tests
├── requirements.txt
├── .env.example
└── README.md
```

`ml/model/*.pkl` and `data/processed/` are listed in the original `.gitignore`. A fresh clone needs the trained model files (train them, or add them to the repository) before the API will start.

## Prerequisites

- Python 3 with `pip`. The project was developed on Python 3.14 on Windows. Python 3.11 or 3.12 is likely safer for compiled packages such as PyTorch and scikit-learn, but this has not been verified here.
- Git.
- A [Groq](https://console.groq.com) API key and a [Tavily](https://tavily.com) API key.
- Internet access. The embedding model is downloaded from Hugging Face on first use, and live search and the LLM are remote services.

## Installation and Setup

```bash
git clone <your-repository-url>
cd misinformation-detector
python -m venv env
```

Activate the environment:

```bash
# Windows (PowerShell)
.\env\Scripts\Activate.ps1

# macOS / Linux
source env/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create the `.env` file (see [Environment Variables](#environment-variables)), then prepare the data and models. Run all commands from the project root, because the code loads files by relative path.

1. Download the Kaggle "Fake and Real News Dataset" and place `Fake.csv` and `True.csv` in `data/raw/`.
2. Clean and combine the data, then train the classifier:

```bash
python notebooks/02_clean_data.py
python ml/train.py
```

3. Build the vector database from the curated evidence:

```bash
python ml/build_vector_db.py
```

Skip steps 1 and 2 if `ml/model/logistic_model.pkl` and `ml/model/tfidf_vectorizer.pkl` already exist, and skip step 3 if `data/evidence/chroma_db/` already exists.

## Environment Variables

The code reads these two variables through `python-dotenv`:

| Variable | Purpose |
|---|---|
| `GROQ_API_KEY` | Groq API access for the LLM (explanations and claim extraction) |
| `TAVILY_API_KEY` | Tavily API access for live web search |

`.env.example`:

```env
GROQ_API_KEY=your_groq_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
```

Copy it to `.env` and add your real keys. `.env` is excluded from Git. On a hosting platform, set the same two names in its environment-variable settings instead.

## Running the Application

Start the backend from the project root:

```bash
python -m uvicorn backend.main:app --reload
```

- The API listens on `http://127.0.0.1:8000`.
- Interactive API docs are available at `http://127.0.0.1:8000/docs`.
- `backend/main.py` is set up to serve the `frontend/` folder at `/`, so opening `http://127.0.0.1:8000` shows the web interface. *(Confirm this mount is present in your copy of `backend/main.py`.)*

Alternatively, serve the frontend separately on port 5500. `script.js` calls `http://127.0.0.1:8000` when the page is loaded from port 5500:

```bash
cd frontend
python -m http.server 5500
```

Then open `http://127.0.0.1:5500`.

## API Documentation

No authentication is required. CORS is currently open to all origins.

### `POST /verify`

Verifies a single claim.

Request body (`claim` is required, 1 to 2000 characters):

```json
{ "claim": "Did NASA find water on the moon?" }
```

Response fields:

| Field | Type | Description |
|---|---|---|
| `claim` | string | The claim that was checked |
| `ml_verdict` | string | `Likely True`, `Likely False` or `Uncertain` |
| `ml_confidence` | number | Classifier probability of its chosen class |
| `evidence` | array | Retrieved evidence items (curated first, then live) |
| `has_relevant_evidence` | boolean | Whether any usable evidence was found |
| `grounded_verdict` | string | `Supported`, `Contradicted`, `Insufficient Evidence`, `Conflicting Evidence` or `Not a Factual Claim` |
| `explanation` | string | LLM explanation based on the evidence |
| `supporting_sources` | array | Source names the LLM cited as supporting |
| `contradicting_sources` | array | Source names the LLM cited as contradicting |

Illustrative response (values are examples, not recorded output):

```json
{
  "claim": "Did NASA find water on the moon?",
  "ml_verdict": "Likely False",
  "ml_confidence": 0.71,
  "evidence": [
    {
      "title": "NASA confirms water on sunlit surface of the Moon",
      "source": "NASA",
      "date": "2020-10-26",
      "url": "https://www.nasa.gov/press-release/nasa-s-sofia-discovers-water-on-sunlit-surface-of-moon/",
      "category": "science",
      "content": "...",
      "distance": 0.66,
      "source_type": "curated"
    }
  ],
  "has_relevant_evidence": true,
  "grounded_verdict": "Supported",
  "explanation": "...",
  "supporting_sources": ["NASA"],
  "contradicting_sources": []
}
```

Live search items use the same fields, with `source_type` set to `live_search`, `category` set to `live_search`, and `date` set to `N/A`.

### `POST /verify-video`

Fetches a YouTube transcript, extracts claims, and verifies each one.

Request body (`url` is required, 1 to 500 characters):

```json
{ "url": "https://www.youtube.com/watch?v=VIDEO_ID" }
```

Response fields: `video_id`, `transcript_char_count`, `claims_found`, and `results`, an array where each item has the same fields as a `/verify` response plus `curated_count` and `live_count`. A claim that fails to process is returned with `ml_verdict` and `grounded_verdict` set to `Error`.

### Errors

- `400`: empty input, or the transcript could not be retrieved (for example captions disabled or video unavailable).
- `500`: an unexpected failure, such as an LLM or search service error.

### Other routes

- `GET /health`: returns a short "running" message. *(Added for deployment; confirm it exists in your copy.)*
- `GET /docs`: FastAPI's generated documentation.

## Data Storage

There is no relational database. Curated evidence lives in a persistent ChromaDB collection named `evidence_collection` under `data/evidence/chroma_db/`. Each entry stores the evidence text as the document, an ID such as `ev001`, and the metadata fields `title`, `source`, `date`, `url` and `category`. The source records are in `data/evidence/evidence.json`. Verification history is stored only in the user's browser through `localStorage`.

## Usage Guide

1. Open the web interface.
2. In **Text Claim** mode, type a factual claim and press **Verify** (or `Ctrl + Enter`).
3. While it runs, a progress panel is shown. The result opens in a side panel with the verdict, the classifier's separate prediction and confidence, the explanation, and the evidence and sources.
4. In **YouTube** mode, paste a video link that has captions. Each extracted claim appears as an expandable card with its own verdict and evidence.
5. Click **History** to see previous checks stored in this browser.

## Testing

There is no automated test suite, and the `tests/` folder contains no tests. Testing so far has been manual, using a matrix of cases: clearly true and false claims, claims that only live search can answer, fabricated claims, nuanced claims, empty and very long input, non-factual input, and several video cases (English, no captions, Hindi, no factual claims). Classifier metrics from the training run on the held-out 20% split of the Kaggle dataset were accuracy 0.986, precision 0.981, recall 0.993 and F1 0.987. These reflect that dataset only (see limitations).

## Security Considerations

- Keep API keys in `.env` or the host's environment settings. Never commit them, and rotate any key that has been exposed.
- The backend currently allows requests from any origin (`allow_origins=["*"]`). Restrict this to your own domain for a public deployment.
- There is no rate limiting. Anyone with access to a public deployment can use up your Groq and Tavily quotas.
- `frontend/script.js` builds the evidence list with `innerHTML`, and live search results come from third-party websites. Text from those results should be escaped or inserted with `textContent` before this is exposed publicly.
- The project deliberately does not scrape platforms that forbid automated access (Instagram, Facebook, X, Telegram).

## Known Limitations

- The classifier learns writing style from a dataset whose fake and real articles come from different outlets. It can be confidently wrong about facts, and its high accuracy does not measure real-world fact checking.
- The curated knowledge base is small (20 documents), so most claims depend on live search, whose results are not independently vetted.
- Retrieval only checks the best match against the relevance threshold, so a loosely related item can still appear in the evidence list.
- Claim extraction from transcripts is not grounded in evidence and can misstate or invent a claim.
- The classifier and claim extraction assume English text.
- Video verification depends on captions. YouTube blocks transcript requests from many cloud-hosted servers, so this feature may fail on a cloud deployment (it was observed failing on Vercel) while working locally.
- Serverless hosting limits function run time, so long videos may time out.
- LLM verdicts can still vary between runs. The two-sample vote reduces this but does not remove it.
- The "Web Article" mode and server-side history are not implemented.
- History is per browser and is lost if site data is cleared.

## Future Improvements

These are proposals, not implemented features:

- Let users paste a transcript so video checks work where YouTube blocks requests.
- Expand the curated knowledge base and add fact-check archives.
- Filter each retrieved item for relevance, not just the top match.
- Compare against a transformer classifier such as DistilBERT.
- Add multilingual support, starting with Hindi.
- Add rate limiting, restricted CORS and output escaping in the frontend.
- Add automated tests for the classifier, retrieval and API.

## Contributing

Contributions are welcome. Open an issue to discuss a change, fork the repository, create a branch, and open a pull request with a short description of what changed and how you tested it. Do not commit API keys, `.env` files or large generated data.

## License

No license has been specified for this repository. Add a `LICENSE` file before others reuse the code.

## Author

To be added by the repository owner.
