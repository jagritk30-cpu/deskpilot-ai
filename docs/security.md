# Security review and threat model

This demo contains only fictional data. Run it on a trusted machine. Anyone who can reach the demo picker can deliberately start a new session as any of the three personas. Production needs an identity provider, verified organization membership and lifecycle management. No demo identity receives admin access.

|Threat|Control and evidence|Residual risk|
|---|---|---|
|Identity supplied in chat or forged tool arguments|Signed user and tool claims, session lookup, fixed schemas, scoped queries, account-switch browser check|The trusted API signs delegations. A compromised API can impersonate demo sessions.|
|Token substitution or replay|Distinct audiences, independent browser and delegation keys, expiry, random tab binding, logout revocation, server-side draft lifecycle|The two browser credentials stolen together can be replayed until revocation. A short-lived internal bearer remains replayable within its scope.|
|Prompt injection through text, speech, history, tools or documents|Unicode normalization, deterministic screens, no arbitrary tool or SQL access, untrusted evidence filtering, constrained selection, safe rendering|Pattern matching misses paraphrases, languages and encodings. Files are administrator managed. There is no upload endpoint.|
|Cross-user reads and writes|Signed scope, current session, owner predicates, API role denied leave and ticket tables, separate MCP role and transactional row lock|Row isolation is enforced in service code. Separate database roles limit table permissions. Add row-level security for defense in depth.|
|Private content in responses or logs|Redaction of common email, phone, government ID, card, bank, secret and token patterns, no raw prompts in request logs, source checks|Names, unusual identifiers and free text can escape detection. Sanitized chat and tickets persist. Define retention and deletion processes before real use.|
|Resource exhaustion and browser abuse|Loopback exposure, no cross-origin CORS grants, strict cookie, per-tab header, nginx body bound, JSON-only POSTs, 1,200-character limit, per-process rate cap, timeouts and CSP|Proxy callers may share a rate bucket. Use TLS, secure cookies, trusted proxy configuration and distributed limits for shared deployments.|
|Fabricated answers|Only validated passage indices become policy answers, with abstention and a simple conflict rule|Correct quotation does not establish relevance or completeness. Review actual excerpts.|
|External processing|Default retrieval runs inside Compose. A configured remote model receives a redacted query and eligible policy sentences if enabled.|Speech recognition may use browser-vendor servers. Do not submit confidential audio. Get consent and review provider retention before deployment.|

## Key handling

The bootstrap role runs only during provisioning. Generated API and MCP database passwords and signing material are held in dedicated local volumes. Runtime mounts are read-only. The shared delegation key stays inside the trusted service pair. The tool service does not receive the browser key. Gemini and optional OpenAI keys are passed only to the API. The default bootstrap password is public demo configuration on an unexposed database port. Set a unique value before initializing a shared installation. Changing the variable alone does not rotate a password in an existing database.

Keep .env ignored. Review staged content with `git diff --cached` and use `gitleaks dir . --redact` locally before publishing. Also scan Git history before sharing an existing repository. Revoke any exposed secrets at their source. Do not share Docker inspect output, full environment dumps, session bindings or recordings of tokens.

## Private data example

A ticket description containing `Contact alex@example.org` becomes `Contact [redacted]` before storage, display and playback. The browser workflow test verifies the sanitized text reaching speech synthesis. A rejected prompt records the employee, request ID, event category and timestamp. The runtime API can insert audit records but cannot read the audit table. This is a code and functional review, not an external security certification.

## Gemini and publication controls

Store GEMINI_API_KEY only in the root ignored .env or API process environment. The Compose build contexts exclude environment files. No VITE variable, health response, browser fixture or CI secret contains the credential. Check configuration with `docker compose config --quiet`. Anyone controlling the Docker daemon can inspect container environments. Restrict that access. Rotate the key at Google if exposed.

The server sends no session, delegation, draft token, employee record or previous interaction to Google. Common secret patterns and actual configured credentials are stripped from user content. SDK logging is restricted, application failures expose stable categories and live eligibility errors are sanitized. The error handlers never print raw response bodies. Storage is disabled for Interactions. [Google’s free tier](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.8-flash) may use content to improve products. Submit fictional material only. A configured key cannot prove free-tier eligibility. Confirm free access and disabled billing before using it.

The publication audit covers the Git candidate set, including screenshots and generated JSON. Generated caches, dependencies, private environment files, build output and database volumes must stay excluded. Recheck the file list and scan any later changes before pushing.
