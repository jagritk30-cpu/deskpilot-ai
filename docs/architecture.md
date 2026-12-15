# Design and milestones

A same-origin React client calls FastAPI via nginx. FastAPI owns session validation, conversation history, retrieval and the LangGraph state machine. The separate Streamable HTTP MCP service owns personal operations. Only that runtime role can read balances and insert tickets. PostgreSQL stores both the business records and pgvector index. A bootstrap process runs migrations, loads fixtures and synchronizes Markdown before API readiness.

Policy answers use evidence selection with exact source spans. The no-key path extracts ranked passages directly. Gemini, Ollama and optional OpenAI models select evidence through constrained JSON. The model has no authority to issue credentials, choose an employee or approve writes. Browser speech uses the same message endpoint as typing.

Build and verify in the order in [the acceptance plan](requirements-mapping.md). Exercise real services before capturing evidence. Keep live model and hardware checks separate from deterministic tests.

## Request flow

1. The demo picker posts a permitted fictional ID. The API sets an HttpOnly cookie with a signed one-hour JWT and returns a random per-tab value. Its digest is signed into the JWT. Each protected route verifies both pieces and the database session. Re-login revokes the previous session on that browser.
2. The message endpoint checks conversation ownership. Only a previously validated source title is used for follow-ups. A typed LangGraph state passes through normalization, session validation, screening and classification. Routing rules select fixed operations. The browser receives completed node names as NDJSON, followed by a single sanitized Reply. The stream never carries hidden reasoning or raw evidence candidates.
3. Policy retrieval uses PostgreSQL vector cosine similarity plus English full-text rank. For this 20-section collection exact scanning is intentional. The GIN index supports keyword filtering. The vector column accepts different configured dimensions across complete reindexes. Before scaling, fix dimensions and benchmark a cosine HNSW index against exact recall.
4. Evidence gates require a minimum cosine similarity, query-term coverage and support for specific qualifiers. Candidates with suspicious instructions or PII are excluded. Different text under the same heading across retrieved files produces a conflict response. This conservative heuristic cannot resolve arbitrary semantic contradictions. Models only return sentence indices. The server validates them and copies exact sentences plus source metadata.
5. Personal lookups use the official MCP SDK over Streamable HTTP. The backend signs a 30-second token for one named tool. The server checks issuer, audience, expiry, subject, scope and session. It binds that principal to the current request. Each query includes an owner condition or follows an already authorized parent. No employee parameter exists in the tool contract.
6. A ticket draft lives for five minutes. Only the decision endpoint accepts its signed preview. A confirm operation invokes the graph again with server-supplied approved state. MCP locks the draft row, compares the proposal, inserts the ticket and event, and links the ID in one transaction. Reconfirming the same preview returns its existing ID. Cancellation updates only an uncommitted draft. Two separately confirmed previews represent two requests.
7. The API stores sanitized turns without preview tokens. Ticket events are authoritative for confirmed submissions. Refreshing the conversation intentionally does not restore an active confirmation button.

## Operational boundaries

The graph has a recursion limit of 14 and no cyclic edges. An invocation has a 105-second deadline. MCP has a 12-second budget and one transport connection retry. The client does not retry a write after an ambiguous response. A caller can repeat the same decision safely while the token is valid. JSON logs include request IDs, stage names, tool durations and exception categories. A conversation UUID correlates chat requests. Authenticated metrics are process-local. The health endpoint checks liveness and readiness checks the index and MCP connectivity independently of optional providers.

## Integration references

The implementation uses the [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api), the [MCP Python SDK v1 maintenance line](https://py.sdk.modelcontextprotocol.io/v1/), [FastAPI JWT patterns](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/), [pgvector operators](https://github.com/pgvector/pgvector), [Ollama structured output](https://docs.ollama.com/capabilities/structured-outputs), [Ollama Docker instructions](https://docs.ollama.com/docker) and [OpenAI structured output](https://developers.openai.com/api/docs/guides/structured-outputs). The Python lock pins MCP 1.30.0. Treat a v2 upgrade as a transport and schema migration and rerun discovery and all five operations.

## Gemini boundary

The provider factory reads LLM_PROVIDER. Gemini is the primary choice. An explicit extractive run needs no model. OpenAI remains available for compatibility and Ollama stays local. Deterministic fakes are injected by tests only. The model receives a redacted question and validated passage sentences. The API uses [Google Gen AI for Python](https://github.com/googleapis/python-genai) 2.34.0 with [Interactions](https://ai.google.dev/gemini-api/docs/interactions), storage disabled and no automatic continuation. Only the structured array of indices is accepted. Extra fields, malformed data and out-of-range choices fail validation. An empty list leads to abstention. The browser receives progress events and one validated result.

The configured 45-second provider deadline includes all attempts and backoff. SDK retries are controlled separately to prevent nested retries. HTTP 400, 401, 403, 404 and 429 stop immediately. Only network failures, timeouts and HTTP 500, 502, 503 and 504 are eligible for bounded retries. Health reports the selected provider and configuration state. Database and MCP readiness never trigger a paid or quota-limited inference check.

A confirmed ticket and personal records never pass through a language model. The explicit operator probe checks both routes alongside real inference when configured.
