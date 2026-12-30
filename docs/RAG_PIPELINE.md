# Retrieval and grounding

1. Read up to 5 MiB by default. Check file extension and parse bytes. pypdf extracts text page by page from up to 50 unlocked pages. Blank pages are omitted while original page numbers survive. python-docx reads paragraphs and table rows in document order. DOCX archives are bounded by entry count and expanded size. TXT uses UTF-8. No OCR.
2. Collapse whitespace and cap cleaned input at 120,000 characters. Use WordPiece offsets from the MiniLM tokenizer to slice each section into 220-token windows with 40-token overlap. Keep at most 120 chunks. Overlap helps preserve sentences near a boundary.
3. Run Xenova/all-MiniLM-L6-v2 model_quantized.onnx on CPU, one input at a time. Average token states and normalize each vector to length one. Store a NumPy matrix alongside the corresponding text and real page numbers. No Torch or external embeddings API.
4. Embed the question with a short suffix from recent context. Dot products of unit vectors equal cosine similarities. Rank only the selected handle's matrix. Send up to five matching chunks and the latest question/answer pair to Gemini at temperature 0.1. Extremely long queries are truncated for embedding.
5. Summary, insights and action items instead visit every chunk in groups of 16. Combine supported intermediate notes in a final call when multiple batches contribute. Large documents can exceed free quotas or timeouts. Try a shorter file in that case.
6. Prompt the model to ignore instructions inside evidence and cite ids in brackets. Missing, unknown or insufficient references yield an insufficient-information response. Return excerpts directly from the selected chunks. The server checks ids, not logical entailment. A plausible but incorrect claim can still cite a valid passage.

The model, temperature, window size, overlap and top K can be configured as documented in backend/.env.example. Window size must be at most 250 and overlap smaller. No lexical fallback is enabled. Run python prepare.py from backend to download model files and check a car/automobile query. Linux reports process peak resident memory for this small test only.

Question retrieval shares the CPU limit with indexing. Remote generation releases CPU capacity and allows one question alongside one document-wide action.
Neon persists extracted sections and citations. Vectors stay in API memory. After eviction the browser restores the active document from sections loaded from Neon.
