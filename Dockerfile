FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md SUBMISSION.md Makefile ./
COPY src/ ./src/
COPY tests/ ./tests/

RUN pip install --no-cache-dir -e .

CMD ["python", "-m", "src.cli", "--calls", "10000"]
