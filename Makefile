.PHONY: install api web dev test lint typecheck check bench demo docker clean

install:        ## install backend + frontend deps
	uv sync
	cd frontend && npm install

api:            ## run the API with autoreload
	uv run uvicorn provenant.api.app:app --reload --port 8000

web:            ## run the cockpit dev server
	cd frontend && npm run dev

test:           ## run the test suite
	uv run pytest -q

lint:           ## ruff
	uv run ruff check src tests evals

typecheck:      ## mypy --strict
	uv run mypy src/provenant evals

check: lint typecheck test  ## lint + types + tests

bench:          ## print the BillAudit-Bench leaderboard
	uv run python -m evals.scorer

demo:           ## run a headless demo audit
	uv run provenant demo

docker:         ## build + run the whole stack
	docker compose up --build

clean:
	rm -rf data/runtime .pytest_cache .ruff_cache .mypy_cache .coverage
