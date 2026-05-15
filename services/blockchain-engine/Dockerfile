# Stage 1: Builder
FROM python:3.12-slim as builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

# Installation des dépendances de build
RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*

# Création du virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY ./services/blockchain-engine/requirements.txt .
# On copie aussi le module partagé
COPY ./services/shared /build/shared
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install -e /build/shared

# Stage 2: Runner
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Création d'un utilisateur non-root
RUN addgroup --system medchain && adduser --system --group medchain

WORKDIR /app

# Copie depuis le builder
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /build/shared /app/shared
COPY ./services/blockchain-engine /app

RUN chown -R medchain:medchain /app
USER medchain

EXPOSE 8000
CMD ["uvicorn", "src.interfaces.api:app", "--host", "0.0.0.0", "--port", "8000"]
