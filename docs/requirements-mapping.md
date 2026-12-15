# Acceptance and review

The workspace began empty. The initial milestones were architecture, Compose and schema, MCP, retrieval, graph, security, UI, verification and handoff. Checks below refer to the local demo configuration. “Verified” applies only to the listed checks.

|Phase|Acceptance criterion|Implementation and check|Result|
|---|---|---|---|
|0|Plan and conventions|AGENTS.md, architecture.md, this map|Done|
|1|Frontend, API, database and standalone tool server launch|docker compose up --build, service health, real Chrome login|Verified|
|1|pgvector and migration lifecycle|Alembic revision 001, 10 policy files, 20 indexed sections, exact cosine search, seed reruns|Verified|
|2|SDK discovery and execution|test_mcp.py discovers five tools, test_integration.py exercises all personal operations|Verified|
|2|E102 data with access controls|Dashboard, get_my_leave_balance, get_my_leave_history and denied E103 ticket|Verified|
|3|Retrieval, evidence and citations|Five positives, missing relocation policy, update and deletion rollback, document injection, simulated conflict|Verified|
|4|Graph routing and bounded execution|API evaluation JSON, follow-up test and visible activity|Verified|
|5|JWT, PII and domain boundaries|Expiry, signature, audience, issuer, missing claim, tab mismatch, logout, injection, IPL, account isolation and redaction tests|Verified|
|6|Dashboard, assistant, library and ticket views|React production build, login switch, history API, source expansion, ticket event, 390px viewport|Verified for tested flows|
|6|Voice input, transcript editing, shared graph and playback|17 adapter tests plus synthetic Chrome workflow including refusal and redacted playback|Automated path verified|
|6|Real speech recognition and audible output|Browser code implemented, no physical microphone or speaker exchange in automation|Incomplete. Record and listen to one real exchange before submission.|
|6|Ticket confirmation, persistence, duplicate prevention and ownership|MCP writes in transaction, API reread and dashboard click, cancel, foreign user, invalid and duplicate tokens|Verified|
|7|Ten questions, two direct injections and extra domain refusal|12 entries reproduced in README and evaluation.json|12/12 in extractive mode|
|8|Compose, .env.example, README, real screenshots and CI|Make targets, documented variables, browser captures, .github/workflows/ci.yml|Verified locally. Hosted CI unrun.|
|8|No credentials committed|Ignored .env and runtime volumes, offline secret scan|Checked locally|
|8|Optional provider alternatives|OpenAI SDK parse tested using in-memory HTTP transport. See evaluation.md for Ollama results.|Paid OpenAI request unverified. No key needed for local mode.|
|8|Application submission|Loom URL placeholder|No publication, recording or application submission performed.|

## Ten-minute engineering review

1. **Minutes 0–2.** Start the stack and inspect the three personas. Check that the browser sees one origin and no model credential. The most important demo limitation is the public login picker.
2. **Minutes 2–4.** Inspect a source excerpt and ask about an unsupported expense. Compare the JSON report to the source file. The default encoder trades semantic recall for reproducible, offline startup.
3. **Minutes 4–6.** Follow the session through FastAPI, the SDK client and the server scope check. Verify a foreign ticket is unavailable. No model can nominate a different owner.
4. **Minutes 6–8.** Confirm a ticket and review the persistence and duplicate tests. Look for a single event and a stable ticket number. The integration suite leaves clearly fictional records in E102 and E104.
5. **Minutes 8–10.** Check the graph, model-provider test and voice path. Review the difference between synthetic browser events and live speech. The strongest evidence is executable integration coverage. Remaining product risks include device reliability, limited intent coverage, same-heading conflict heuristics and the absence of production SSO.

The separate live Ollama run passed 5/5 policy checks after two iterations. The live MiniLM similarity check passed. See [test evidence](evaluation.md) for scope and retained reports.

## Gemini submission pass

|Requirement|Evidence|Status|
|---|---|---|
|Gemini primary, configurable model and limits|backend/gemini.py, provider factory, Compose and .env.example|SDK transport fixtures and missing-key UI passed|
|Five live submission scenarios|scripts/test_gemini.py and test_submission_scenarios|Extractive harness passed. Authenticated model lookup passed. Live RAG timed out before scenario A completed|
|No secret exposure|Ignored .env, build exclusions, API-only sentinel, redacted local scan|Passed for the reviewed candidate|
|Security isolation|Tool and graph tests, validation of sources and model output|Passed locally|
|Voice|17 tests and Chrome workflow|Synthetic checks passed. Physical exchange pending|
|Review and submission|[Final report](final-submission-report.md) and [file list](tree.md)|Publication requires explicit approval. Hosted CI unverified|
