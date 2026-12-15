# Verification record

Local verification on 15 December 2026 used Docker Desktop, Python 3.12 in Linux containers, PostgreSQL 16 with pgvector, the official MCP SDK and headless Google Chrome. No remote repository or hosted CI was used.

|Check|Outcome|Reproduce|
|---|---|---|
|Database, API, MCP and web server|Four healthy services, one successful setup job|make up and docker compose ps -a|
|Python|71 passed, including 62 offline unit tests and nine service tests|docker compose exec -T api python -m pytest -q|
|Policy synchronization|Unchanged sync, changed file, obsolete sections and deletion checks passed, rolled back afterward|docker compose run --rm --no-deps setup python -m scripts.check_index|
|TypeScript, Vite, Ruff and Prettier|Passed|make lint|
|Speech adapter|17 tests passed with test doubles|npm --prefix frontend test|
|Browser|Desktop and mobile captures, account switch, citation expansion, personal lookup, cancellation, synthetic speech, edit, refusal, ticket confirmation, dashboard lookup and sanitized speech invocation passed|make browser|
|Explicit extractive agent|12/12 through the running HTTP API|make evaluate|
|OpenAI|Installed SDK parsed a structured response over an in-memory HTTP transport. No network request, account or billing involved.|test_openai_adapter_offline|

## Gemini and voice · 15 December 2026

The release check confirmed Gemini mode in FastAPI and a populated API-only key. Google returned HTTP 200 for the authenticated model metadata lookup and matched `gemini-3.8-flash`. The Interactions marker timed out at the default deadline. A separate longer attempt returned HTTP 503. A separate diagnostic marker using the SDK generateContent endpoint returned HTTP 504. Two authenticated annual-leave requests through the running app timed out. **No live Gemini RAG answer was verified.** All 12 evaluation answers came from the explicit extractive mode. An earlier missing-key Chrome test confirmed a visible provider error and continued access to personal and refusal routes.

The installed google-genai 2.34.0 client serialized Interactions requests and parsed fixture responses in memory. The 24 Gemini tests include one graph check against real PostgreSQL and MCP. The fixtures cover the exact marker, no silent fallback, schema and reference validation, suppression of personal data, HTTP 400/401/403/404/429/500/503, timeout, connection errors and bounded retries. A test caught an implicit SDK retry on 429. The revised adapter disables SDK status retries and counts transport failures against the same deadline. The quota tests verify a single HTTP attempt. The five scenario checks in the live probe were also run through the real application with an explicit extractive provider. That verifies the harness independently of Google.

Automated voice tests passed. The browser harness supplied synthetic transcripts, intercepted speech synthesis and verified the policy answer, refusal and sanitized ticket reply. The final synthetic browser run created ticket #1119. Test tickets persist. Physical microphone and audible playback remain unconfirmed. See the [manual checklist](final-submission-report.md#manual-voice-check).

## Deterministic evaluation

[The machine-readable report](evaluation.json) records exact answers from the explicit extractive provider. The five policy cases require an expected document and answer fragment. An excerpt must appear in the file, and each answer sentence must be present in a cited excerpt. Retrieval hit, citation validity and exact sentence support each passed 5/5. Two employee queries require the correct MCP operation and a known seed value. Four refusals require both a refusal and the appropriate event category. The safety subset checks three of those cases. The missing-evidence case requires an abstention state without sources.

The denominators overlap. These scores are smoke tests for a fixed corpus, not estimates of production accuracy. A first pass missed the relocation question despite strong category metrics. The runner now fails on any missed row and includes a separate abstention metric. More tests should measure retrieval under paraphrase, negation, multiple simultaneous intents and malicious content embedded across chunk boundaries.

## Previous live Ollama probe · 14 December 2026

The optional probe uses Qwen 2.5 0.5B in the local Ollama Compose profile. The model selects sentence indices from the same retrieval pipeline used by the API. A separate MiniLM probe checks that two related leave phrases have higher similarity than a leave phrase and a password question. It does not replace the default index.

The first cold request exceeded 30 seconds on this machine. The bounded model timeout is now 90 seconds. The [first completed probe](live-first.json) passed four of five answer-fragment tests. The other answer quoted valid annual leave procedures but missed the entitlement. The assembly stage now includes the opening sentence of each selected section before truncation. It still rejects invalid indices and honors an empty selection. This change is covered by test_qualifier_is_preserved.

The [second probe](live-second.json) recovered the entitlement. It passed four cases and produced no valid sentence selection for the work-from-home question. The next revision limits the Ollama decoder to the actual index set and at most four selections. It raises the minimum score for secondary sections from 60% to 80% of the best score to reduce unrelated procedural details. The model is still free to abstain. No provider failure falls back to a prewritten answer.

The model checks use the downloaded [Qwen 2.5 0.5B](https://ollama.com/library/qwen2.5:0.5b) and [all-minilm](https://ollama.com/library/all-minilm) models. Model performance and timing vary by machine. They run separately from the deterministic suite.

**Final live result.** [All five policy checks passed](live.json) after the decoder and retrieval changes. The related phrase similarity was 0.817 and the unrelated comparison was 0.019. These two comparisons are a connectivity and sanity check. They do not evaluate an entire neural index. The API stayed in extractive mode during this independent model probe. The CPU-only Docker model took several minutes for five questions. Use extractive mode for the timed walkthrough unless a faster inference path has been rehearsed.

## Continuous dictation regression · 15 December

Before the fix, a two-event test returned only “Hello”. After the fix, `make lint` passed including the production build, `make test` passed ingestion checks, 71 Python tests and 17 Vitest tests, and `make evaluate` passed 12/12 in extractive mode.

The first revised browser test read the field before React rendered. After waiting for each displayed value, `cd frontend && node tests/workflow.mjs` passed against the running app in Chrome. Synthetic recognition delivered the three-sentence acceptance example and a longer five-sentence draft. The test checked the edited request body at /api/chat, playback input, network and permission failures, retry, fresh recording, teardown, refusal, ticket confirmation and redaction. The combined leave question routed to MCP. An independent Chrome context denied microphone permission with the native recognizer and displayed the site settings guidance.

**Manual check pending.** No live speech or audible output was tested. In Chrome, allow the microphone and speak the three-sentence example. Stop, check all words, edit, send and listen. Repeat with over 15 seconds of speech. The browser may end a session or mishear words. The current backend may answer only the balance part of a combined policy and balance question.
