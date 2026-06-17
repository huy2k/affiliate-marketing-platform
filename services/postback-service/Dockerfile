FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy shared library first
COPY shared /tmp/shared
RUN pip install --no-cache-dir /tmp/shared

# Copy service files
COPY services/postback-service/pyproject.toml .
COPY services/postback-service/app ./app
COPY services/postback-service/alembic ./alembic
COPY services/postback-service/alembic.ini .

# Install dependencies
RUN pip install --no-cache-dir -e .

EXPOSE 8004

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8004"]
