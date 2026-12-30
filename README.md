# DocMind

Ask questions about one document at a time. Upload a text PDF, DOCX or UTF-8 TXT file, generate a summary, find insights or list action items. Expand the cited passages to verify an answer. Each chat keeps its own document and history in Neon PostgreSQL. This browser retains an anonymous access token.

**Deployment status:** See [verification log](docs/PROGRESS.md). The repository includes a Render Blueprint. A successful build alone does not verify live answers.

## Local setup

Use Python 3.13 and Node 22.12+ with npm. Run these commands from the repository root in separate terminals.

### API (Windows PowerShell)

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

For first setup only, enter a free Gemini API key in backend/.env. Set DATABASE_URL to the pooled Neon connection URL in the same file. Without it, new profiles use legacy local mode. Keep that file private. On Linux or macOS substitute python3.13, .venv/bin/python and cp. The first prepare step needs internet access for the tokenizer and the quantized MiniLM model.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe prepare.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000 --no-access-log
```

### Web

```sh
cd frontend
npm install
npm run build
npm run dev
```

Open http://localhost:5173. The default API is http://localhost:8000. Set VITE_API_URL before building to override it. Never put secrets in Vite variables. The explicit offline preview mode (npm run build -- --mode offline) is for UI diagnostics with cached Vite, React, Tailwind and Lucide. It uses native fetch, React state and plain text. It still requires an API for uploads.

## Demo

Upload [the synthetic Willow brief](samples/launch.txt). Ask who prints the cards, check the excerpt and ask what the budget is. Try a second document in New chat, then refresh and return to the first chat. Use Settings to clear chats. No login, cross-device sync, OCR or multi-document search.

Use public or synthetic data only. Neon stores extracted text, replies and citations. Clear chats before clearing site data. The API temporarily processes uploads. Questions, recent context and relevant passages are sent to Gemini. Full-document actions send all indexed text in batches. Inspect citations before relying on model output.

## Repository guide

| Location | Purpose |
| --- | --- |
| backend/app | FastAPI routes, file validation, MiniLM and Gemini |
| backend/tests | Synthetic unit and integration tests |
| backend/prepare.py | Model download, ranking and peak memory check |
| frontend/src | React workspace, API client, storage, themes |
| samples | Synthetic demo input |
| .github/workflows/verify.yml | Clean builds and semantic check |
| render.yaml | API and static site configuration |
| AGENTS.md | Development instructions |

[Architecture](docs/ARCHITECTURE.md) · [Roadmap](docs/ROADMAP.md) · [Progress](docs/PROGRESS.md) · [RAG](docs/RAG_PIPELINE.md) · [API](docs/API.md) · [Render deployment](docs/DEPLOYMENT.md)

## Relational storage
Neon uses SQLAlchemy, Alembic and pgvector. Startup verifies the migration before committing. See docs/DEPLOYMENT.md for the recovery copy and docs/ARCHITECTURE.md for the six tables.
