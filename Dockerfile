FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install --no-cache-dir -e .

COPY app ./app
COPY alembic.ini ./
COPY alembic ./alembic

RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
