test:
	pytest -q

lint:
	ruff check app tests

migrate:
	alembic upgrade head
