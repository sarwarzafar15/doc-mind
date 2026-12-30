# Architecture

Render serves the Vite build as static assets. React and TypeScript render the workspace. Tailwind and CSS provide responsive themes. Zustand stores UI preferences, Axios calls FastAPI, and React Markdown renders answers with raw HTML, links and images disabled.

IndexedDB stores one record per chat containing a unique id, title, last update, turns, sources and optional attachment with extracted sections. LocalStorage keeps theme, sidebar and active id. The original file is not kept by the UI. Browser storage is origin-specific and readable by anyone with that profile. Deletion requests also attempt to forget the server handle.

One Uvicorn worker loads one CPU encoder lazily. Each upload creates a new random handle for an independent document index. The process keeps at most eight indexes and prunes entries older than 30 minutes on POST requests. A restart empties the cache. The client handles HTTP 410 by sending only the active document's sections to /restore and retrying once.

Generation uses the server-side Gemini key. The API uses a CORS allowlist, per-client in-memory POST counter (20/minute), one CPU slot by default (MAX_CONCURRENT), one question and one whole-document action at a time, up to 12 seconds waiting per slot, 45-second provider timeout and outer timeout of three times that value. A timed-out worker thread can continue until its work finishes. The deployment disables access logs. No request text is deliberately logged.

This is a public demo without authentication. CORS does not prevent direct API calls. The API key can incur free quota usage from strangers. Keep billing disabled. File parsers run in-process and malicious or unusually compressed files can exhaust memory. Use synthetic files. Measure real peak memory before broader use.

