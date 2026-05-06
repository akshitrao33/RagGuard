FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for psycopg2 and PDF parsing
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev libmagic1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create data directories
RUN mkdir -p /app/data/chroma /app/uploads

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV CHROMA_PERSIST_DIR=/app/data/chroma
ENV UPLOAD_DIR=/app/uploads

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
