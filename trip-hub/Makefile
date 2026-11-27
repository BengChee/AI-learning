.PHONY: up test lint eval

up:
	docker compose up --build

test:
	docker compose run --rm api pytest -q

lint:
	docker compose run --rm api sh -c "ruff check . && ruff format --check . && mypy ."
	docker compose run --rm web npm run lint

eval:
	docker compose run --rm api python -m evals.run $(ARGS)
