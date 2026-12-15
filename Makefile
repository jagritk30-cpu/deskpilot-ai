.PHONY: up down migrate seed ingest test evaluate lint browser models live
up:
	docker compose up -d --build --wait
down:
	docker compose --profile ai down
migrate:
	docker compose run --rm setup alembic upgrade head
seed:
	docker compose run --rm setup python -c 'from scripts.setup import seed; seed()'
ingest:
	docker compose run --rm setup python -c 'from backend.rag.index import ingest; print(ingest())'
check-offline:
	docker compose exec -T api python -c 'import os,sys; sys.exit(0 if os.environ["LLM_PROVIDER"]=="extractive" else "Run make offline before the deterministic suite")'
test: check-offline
	docker compose run --rm --no-deps setup python -m scripts.check_index
	docker compose exec -T api python -m pytest -q
	npm --prefix frontend test
evaluate: check-offline
	docker compose exec -T api python -m scripts.run_evaluation
lint:
	docker compose exec -T api ruff check --no-cache backend mcp_server scripts migrations
	docker compose exec -T api ruff format --check --no-cache backend mcp_server scripts migrations
	npm --prefix frontend run lint
	npm --prefix frontend run build
browser: check-offline
	cd frontend && node tests/smoke.mjs && node tests/workflow.mjs
models:
	docker compose --profile ai up -d ollama
	docker compose exec -T ollama ollama pull qwen2.5:0.5b
	docker compose exec -T ollama ollama pull all-minilm
live:
	docker compose run --rm --no-deps -e OLLAMA_URL=http://ollama:11434 -e OLLAMA_MODEL=qwen2.5:0.5b api python -m scripts.check_models

.PHONY: offline check-offline gemini-smoke
offline:
	LLM_PROVIDER=extractive GEMINI_API_KEY= OPENAI_API_KEY= docker compose up -d --build --wait
gemini-smoke:
	@test "$(FREE_TIER_CONFIRMED)" = yes || (echo 'Confirm free tier and billing disabled before setting FREE_TIER_CONFIRMED=yes'; exit 1)
	docker compose exec -T api python -m scripts.test_gemini --free-tier-confirmed --app
