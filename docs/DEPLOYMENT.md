# Render deployment

1. Sign in to Render and authorize GitHub access to sarwarzafar15/doc-mind. Use New → Blueprint with main and render.yaml. Review one **Free** Python web service and one static site. Stop if billing or an upgrade is required.
2. Set GEMINI_API_KEY only in the API service using a free Gemini account. Never paste it in the repository, browser code, logs or chat. Confirm GEMINI_MODEL is available on that account. Default is gemini-3.1-flash-lite.
3. Set ALLOWED_ORIGINS to the exact HTTPS static site origin and VITE_API_URL to the HTTPS API origin, without paths or trailing slashes. If URLs are unknown, use https://example.invalid for both until provisioned. Correct both after Render assigns URLs. Redeploy the API and rebuild the static site whenever changing its VITE_API_URL.
4. Check API build logs for tests, semantic ranking and Linux smoke test peak RSS. Check actual runtime memory under concurrent demand separately. One worker keeps one encoder. Check the static build for successful TypeScript and Vite output.
5. Open API /health. Visit the static URL, upload samples/launch.txt and ask "Who prints the welcome cards and by when?" Verify Omar, 11 April and the matching source. Ask for a budget amount and verify no amount is invented. Try summary, insights and actions.
6. Create a second chat with unrelated text. Refresh and reopen both. After a service restart ask again and confirm automatic restoration. Repeat with text PDF, DOCX and a phone viewport. Record real URLs and results in PROGRESS.md.

Free capacity and model quotas are limited. A sleeping API can delay first use. Check service logs without adding request bodies or secrets. CORS errors usually indicate swapped origins, a trailing path or an old frontend build. No persistent disks, hosted database or paid inference are required.

## Current Railway and Cloudflare setup
Railway docmind-api uses backend as root. Use the build and start commands in render.yaml and set GEMINI_API_KEY only on Railway. Set ALLOWED_ORIGINS to https://doc-mind.sarwarzafar.workers.dev. Keep MAX_CONCURRENT at 1 for CPU work. Verify /health and a cited answer after deployment. Cloudflare Workers builds frontend with npm install && npm run build and deploys with npx wrangler deploy --assets ./dist --name doc-mind --compatibility-date 2025-09-09. Set VITE_API_URL to the Railway API origin at build time.

## Neon PostgreSQL on Railway
Create a Free Neon project. Copy the pooled PostgreSQL URL including SSL options from Connect to Railway docmind-api Variables as DATABASE_URL. Never put it in Git, Cloudflare or VITE variables. Use an empty database and a role able to create the docmind_history table. The first authenticated history request creates it. Redeploy the API and frontend. GET /storage should report neon. Confirm Settings offers the Neon import option, upload a synthetic file, ask a question, reload and verify a different browser profile starts empty. Check deletion after reload. The old IndexedDB history stays local unless imported through Settings. Verify imported chats before deleting old browser copies. Deleting browser data first loses access to the cloud workspace. For outages check the connection URL and permissions. Do not replace the browser token.

