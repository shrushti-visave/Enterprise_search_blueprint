test:
	python -m pytest -q

lint:
	python -m ruff check app alembic tests scripts

format-check:
	python -m ruff format --check app alembic tests scripts

migrate:
	python -m alembic upgrade head

evaluate:
	python -m scripts.evaluate_retrieval --mode hybrid --top-k 5
