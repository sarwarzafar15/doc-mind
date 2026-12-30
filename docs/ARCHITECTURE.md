# Architecture

Cloudflare Workers serves the Vite build as static assets. React and TypeScript render the workspace. Tailwind and CSS provide responsive themes. Zustand stores UI preferences, Axios calls FastAPI, and React Markdown renders answers with raw HTML, links and images disabled.

Neon PostgreSQL stores a revisioned JSON snapshot per anonymous workspace (4 MiB maximum). The browser retains a random bearer token and UI preferences. Only the token digest identifies a database row. Anyone with the token or browser profile has access. Clearing site data loses access without deleting remote records. Settings supports explicit import and separate removal of old IndexedDB copies. When DATABASE_URL is absent, new profiles can use legacy storage. Database failures never overwrite history with a blank snapshot.

One Uvicorn worker loads one CPU encoder lazily. Each upload creates a new random handle for an independent document index. The process keeps at most eight indexes and prunes entries older than 30 minutes on POST requests. A restart empties the cache. The client handles HTTP 410 by sending only the active document's sections to /restore and retrying once.

Generation uses the server-side Gemini key. The API uses a CORS allowlist, separate per-client POST counters for history and other operations (20/minute each), one CPU slot by default (MAX_CONCURRENT), one question and one whole-document action at a time, up to 12 seconds waiting per slot, 45-second provider timeout and outer timeout of three times that value. A timed-out worker thread can continue until its work finishes. The deployment disables access logs. No request text is deliberately logged.

This is a public demo without authentication. CORS does not prevent direct API calls. The API key can incur free quota usage from strangers. Keep billing disabled. File parsers run in-process and malicious or unusually compressed files can exhaust memory. Use synthetic files. Measure real peak memory before broader use.


