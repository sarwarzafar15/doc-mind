# Architecture

Cloudflare Workers serves the Vite build as static assets. React and TypeScript render the workspace. Tailwind and CSS provide responsive themes. Zustand stores UI preferences, Axios calls FastAPI, and React Markdown renders answers with raw HTML, links and images disabled.

Neon PostgreSQL stores six related tables through SQLAlchemy. The server compares workspace revisions under a row lock. Changes only rewrite affected rows. History is limited to 4 MiB per workspace. The browser retains a random bearer token and UI preferences. Only the token digest identifies a database row. Anyone with the token or browser profile has access. Clearing site data loses access without deleting remote records. Settings supports explicit import and separate removal of old IndexedDB copies. When DATABASE_URL is absent, new profiles can use legacy storage. Database failures never overwrite history with a blank snapshot.

One Uvicorn worker loads one CPU encoder lazily. Each upload creates a new random handle for an independent document index. The process keeps at most eight indexes and prunes entries older than 30 minutes on POST requests. A restart empties the cache. The current client sends a workspace token and chat UUID for persisted retrieval. The server selects that document by owner, chat and handle, then queries pgvector directly. The cache covers pending saves and local mode. The client handles HTTP 410 by sending only the active document's sections to /restore and retrying once.

Generation uses the server-side Gemini key. The API uses a CORS allowlist, separate per-client POST counters for history and other operations (20/minute each), one CPU slot by default (MAX_CONCURRENT), one question and one whole-document action at a time, up to 12 seconds waiting per slot, 45-second provider timeout and outer timeout of three times that value. A timed-out worker thread can continue until its work finishes. The deployment disables access logs. No request text is deliberately logged.

This is a public demo without authentication. CORS does not prevent direct API calls. The API key can incur free quota usage from strangers. Keep billing disabled. File parsers run in-process and malicious or unusually compressed files can exhaust memory. Use synthetic files. Measure real peak memory before broader use.

## Relational storage
- workspaces identifies a browser token digest and revision.
- conversations has an internal primary key and a workspace-scoped chat UUID.
- documents stores at most one attachment per chat, including extracted sections and file metadata.
- document_chunks keeps ordered source text, page and 384-dimensional MiniLM embeddings.
- messages stores ordered user and assistant rows. Each pair corresponds to one question or document action.
- citations links assistant messages to chunks. An excerpt snapshot preserves historical quotes if chunk boundaries differ.

Conversation deletion cascades to related live rows. A pre-upgrade docmind_history table remains a separate recovery copy. It does not track later edits or deletions. The Alembic version table is migration metadata.
