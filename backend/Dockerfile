FROM python:3.11-slim

WORKDIR /app

# build-essential: some dependencies (e.g. web3's ckzg) compile a small C
# extension on install if no prebuilt wheel matches this exact image.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Local signing keys and issued-PDF storage (see app/services/signing.py and
# app/services/storage.py) — mount a volume here in production so it
# survives container restarts; see infra/docker-compose.yml.
RUN mkdir -p var/keys var/documents

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
