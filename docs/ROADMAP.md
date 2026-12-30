# Implementation plan
1. Initialize the monorepo, configuration and health route. Check local tooling.
2. Validate files, extract page-aware text and test malformed uploads.
3. Measure quantized MiniLM memory, index overlapping chunks and test retrieval and Gemini grounding.
4. Build the responsive chat workspace, actions and evidence viewer.
5. Persist chats in IndexedDB and restore evicted indexes.
6. Test isolation, recovery, failure states, mobile layout and production build.
7. Publish to the specified GitHub repo and provision free Render services.
8. Verify a real upload and cited answer on the live URL, refresh, restore and record results.
9. Move persistence to Neon with per-profile access, explicit legacy import and optimistic concurrency.
10. Normalize workspace storage and persist searchable MiniLM vectors in PostgreSQL.
