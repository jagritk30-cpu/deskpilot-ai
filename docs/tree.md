# Proposed public repository · deskpilot-ai

85 files on the initial main branch. Source, tests and review materials only. This inventory excludes ignored dependencies, private environment configuration, builds and runtime volumes.

```text
deskpilot-ai/
├── .dockerignore
├── .env.example
├── .github/
│   └── workflows/
│       └── ci.yml
├── .gitignore
├── AGENTS.md
├── Dockerfile
├── Makefile
├── README.md
├── alembic.ini
├── backend/
│   ├── __init__.py
│   ├── agents/
│   │   ├── __init__.py
│   │   └── graph.py
│   ├── auth.py
│   ├── contracts.py
│   ├── db.py
│   ├── gemini.py
│   ├── main.py
│   ├── providers.py
│   ├── rag/
│   │   ├── __init__.py
│   │   ├── index.py
│   │   └── search.py
│   ├── security.py
│   ├── tests/
│   │   ├── test_gemini.py
│   │   ├── test_integration.py
│   │   ├── test_mcp.py
│   │   └── test_units.py
│   ├── tickets.py
│   └── tools.py
├── data/
│   └── policies/
│       ├── annual-leave.md
│       ├── equipment.md
│       ├── incident.md
│       ├── onboarding.md
│       ├── password.md
│       ├── privacy.md
│       ├── reimbursement.md
│       ├── sick-leave.md
│       ├── vpn.md
│       └── work-from-home.md
├── docker-compose.yml
├── docs/
│   ├── architecture.md
│   ├── assistant.png
│   ├── dashboard.png
│   ├── evaluation.json
│   ├── evaluation.md
│   ├── final-submission-report.md
│   ├── live-first.json
│   ├── live-second.json
│   ├── live.json
│   ├── login.png
│   ├── mobile.png
│   ├── requirements-mapping.md
│   ├── security.md
│   └── tree.md
├── frontend/
│   ├── .dockerignore
│   ├── Dockerfile
│   ├── index.html
│   ├── nginx.conf
│   ├── package-lock.json
│   ├── package.json
│   ├── src/
│   │   ├── Brand.tsx
│   │   ├── Chat.tsx
│   │   ├── Pages.tsx
│   │   ├── api.ts
│   │   ├── main.tsx
│   │   ├── style.css
│   │   └── voice.ts
│   ├── tests/
│   │   ├── missing-key.mjs
│   │   ├── smoke.mjs
│   │   ├── voice.test.ts
│   │   └── workflow.mjs
│   ├── tsconfig.json
│   └── vite.config.ts
├── mcp_server/
│   ├── __init__.py
│   └── server.py
├── migrations/
│   ├── env.py
│   └── versions/
│       └── 001_initial.py
├── pyproject.toml
├── requirements.in
├── requirements.txt
└── scripts/
    ├── __init__.py
    ├── check_index.py
    ├── check_models.py
    ├── run_evaluation.py
    ├── setup.py
    └── test_gemini.py
```
