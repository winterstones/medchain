FROM python:3.12-slim as builder

WORKDIR /build
ENV PATH="/opt/venv/bin:$PATH"

# Dépendances système pour OCR (libGL, tesseract, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libgl1 \
    libglib2.0-0 \
    tesseract-ocr \
    tesseract-ocr-fra \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/venv
COPY ./services/ai-ocr-service/requirements.txt .
COPY ./services/shared /build/shared

# RUN pip install --no-cache-dir -r requirements.txt && \
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt && \
    pip install /build/shared

FROM python:3.12-slim

ENV PATH="/opt/venv/bin:$PATH"

# Installation des librairies runtime OCR sur l'image finale
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    tesseract-ocr \
    tesseract-ocr-fra \
    && rm -rf /var/lib/apt/lists/*

RUN addgroup --system medchain && adduser --system --group medchain

WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY ./services/ai-ocr-service /app

RUN chown -R medchain:medchain /app
USER medchain

EXPOSE 8000
CMD ["uvicorn", "src.interfaces.api:app", "--host", "0.0.0.0", "--port", "8000"]
