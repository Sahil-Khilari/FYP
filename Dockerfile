# RenalSense: website (React) + API and models (FastAPI) in one container.
# Build:  docker build -t renalsense .
# Run:    docker run -p 8000:8000 renalsense      -> http://localhost:8000

# 1) Build the website
FROM node:22-slim AS web
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2) Server
FROM python:3.11-slim
# MALLOC_ARENA_MAX keeps memory use down when OCR runs in a worker thread (free plan: 512 MB)
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 MALLOC_ARENA_MAX=2
# libGL / glib are needed by OpenCV, which the report reader (OCR) uses
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt
COPY backend/ backend/
COPY --from=web /app/frontend/dist frontend/dist

EXPOSE 8000
# Hosting platforms pass the port in $PORT
CMD ["sh", "-c", "python backend/run.py --host 0.0.0.0 --port ${PORT:-8000}"]
