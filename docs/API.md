# DocMind API

Use the API origin without a path prefix. Interactive schema at /docs. POST requests require Content-Length. Use application/json except for upload.

| Method and path | Body | Success JSON |
| --- | --- | --- |
| GET /health | None | {"status":"ok","service":"docmind"} |
| POST /upload | multipart field file | handle, chunks (count), sections |
| POST /restore | {"sections":[{"page":null,"text":"Synthetic brief"}]} | handle, chunks |
| POST /chat | Query below | answer string and sources array |
| POST /forget | {"handle":"…"} | {"ok":true} even if expired |

Query example (substitute the returned handle)

```json
{"handle":"01234567890123456789012345678901","mode":"ask","question":"When does the pilot open?","history":[]}
```

Mode defaults to ask. Other values are summary, insights and actions. Ask requires a nonblank question up to 1,500 characters. History accepts four strings of up to 600 characters each. Only the last pair is used. A section contains text and a one-based PDF page or null. A source adds a one-based chunk id. Handles grant access to one index. Keep them private. Health only checks liveness.

Errors include detail. Handle 410 by restoring the same chat's sections and retrying once. 413 indicates a size or token limit, 415 an unsupported extension, 422 invalid input, 429 rate or provider quota, 503 a busy or unconfigured service, 502 a provider error and 504 a timeout. Wait before retrying a busy service. Default limits are in backend/.env.example.
Generation uses the Gemini OpenAI-compatible endpoint. Set GEMINI_API_KEY and GEMINI_MODEL on the API service only.

Capacity waits up to 12 seconds per slot. A saturated slot returns 503 with Retry-After of 5 seconds. Gemini quota errors use 429.
