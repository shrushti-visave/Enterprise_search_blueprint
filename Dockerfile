FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml ./
COPY app ./app
COPY scripts ./scripts
COPY data ./data
COPY alembic.ini ./
COPY alembic ./alembic

RUN pip install --upgrade pip && pip install --no-cache-dir -e ".[retrieval]"
RUN useradd --create-home --uid 10001 appuser
RUN mkdir -p /home/appuser/.cache/huggingface \
	&& chown -R appuser:appuser /home/appuser
ENV EMBEDDING_CACHE_DIR=/home/appuser/.cache/huggingface
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
