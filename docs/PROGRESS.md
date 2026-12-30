# Development log

## 1 · Foundation
Found an existing starter scaffold. Verified three health/CORS tests using Python 3.13 with PYTHONPATH=.venv/lib and built the starter with Node 26 and npm 11. Local git init denied and GitHub and npm DNS failed. Initialized public main with AGENTS.md via GitHub connector. Local cache lacks tokenizers and python-docx. Real model inference and peak memory remain to be measured.
## 2 · Ingestion
Six passing tests including malformed input and PDF page cap. DOCX round trip skipped locally due to missing dependency.
## 3 · Retrieval
10 pass, 1 skipped. Synthetic vectors and mocked generation cover isolation, expiry, summary coverage, invalid citations and quota. Hugging Face DNS unavailable here. prepare.py will test real semantic rank and print peak RSS during Render build.
## 4 · Workspace
Implemented themes, sidebar, search, file drop, actions and citations. npm install failed ENOTFOUND. TypeScript and Vite offline preview passed using fetch, React state and plain text. Standard dependencies required for production.
## 5 · Local history
IndexedDB and reindex retry integrated. Offline build passed. Production build failed resolving axios after registry DNS failure.
## 6 · Integration
Edge headless, 390px: offline preview passed synthetic upload, 410 reconstruction, citation, second chat, refresh and reopen with mocked endpoints. Chrome failed to launch. GitHub workflow present but no run reported.
Additional PDF test verified original page 2 after blank page 1. Latest local discovery 11 pass and 1 skipped.
## 7 · Publishing
GitHub main published via connector, confirmed backend, frontend, workflow and free Render Blueprint files. YAML parsed locally. Local .git initialization blocked by workspace permissions. Render account connection and secret entry pending user action.
## 8 · Live verification
Pending both URLs, clean production build, DOCX round trip, real model rank, memory measurement, Gemini answers, mobile live checks and restart recovery. No live deployment verified.
## Gemini migration
Switched generation to Gemini 3.1 Flash-Lite. Local unittest discovery passed 12 tests including mocked Gemini request, skipped DOCX. Production build missing axios. Offline preview built successfully. Live key, Render builds and end-to-end answers remain unverified.
## Chat submission fix
User screenshot confirms deployed UI and indexed 14-page PDF. Form now reads question directly on submission. Edge offline build with mocked API passed direct field insertion, click, whitespace guard and follow-up submission. Local production build still blocked on axios. Cloudflare rebuild and real Gemini answer pending.

## Request contention
User reported immediate busy error after upload. Separated question and document generation slots, retained shared CPU limit and added bounded waits. 14 tests passed, 1 DOCX skip. Mocked simultaneous summary and question passed, plus saturation and release on error. Local npm run build failed resolving axios. Railway rollout and real Gemini responses pending.

## Neon migration
User reports Railway variable configured. Backend discovery passed 18 tests after separating history rate limits. DOCX and live PostgreSQL tests skipped locally. SQLite exercised revision checks and isolation. Offline frontend build passed. Edge with mock storage passed upload, reload, token continuity and deletion after two browser startup timeouts. Production npm build still missing axios and registry DNS failed. PostgreSQL service test added to CI. Actual Railway/Neon writes and Cloudflare refresh pending.
Live verification 2026-12-30: Railway /storage returned neon. Cloudflare displayed Neon in a separate browser profile. Uploaded synthetic samples/launch.txt, received the expected Gemini answer with citation, waited for save and reloaded. Document, question, answer and source reference all survived reload. Legacy import not exercised on live user data.
Removed the header storage indicator. Save errors and retry remain. Verified label absent from offline build. Backend 18 passed, 2 skipped. Standard local build failed resolving axios. Cloudflare rollout pending. No schema changes.
## Relational migration
Local SQLite migration, rollback, legacy readback, revision, isolation and incremental update tests passed. Discovery 22 passed, 2 skipped (DOCX and PostgreSQL). Docker daemon unavailable. Added pgvector CI service. Standard local build missing Axios, offline build passed. Live verification pending.

Live check on 2026-12-30 after commits bbc9da4 and eac7c92: Railway /storage returned Neon, 001_relational and pgvector. The migration verified reconstructed histories and vector self-distances before commit. The existing synthetic Willow conversation, attachment, reply and citation loaded after restart. Two more grounded replies survived reload. The updated Cloudflare client used chat and patch without restore. A second upload of samples/launch.txt in a new chat survived reload with its own empty message list. No user chats were inspected. The old docmind_history snapshot remains in Neon for recovery.
