# ---- 1) build the React app
FROM node:20-alpine AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- 2) FastAPI serves the API and the built app on one port
FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app/backend
COPY backend/requirements.txt .
RUN grep -vi faster-whisper requirements.txt > r.txt && pip install -r r.txt
COPY backend/ .
COPY --from=web /web/dist /app/frontend/dist
RUN mkdir -p /data
EXPOSE 3000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-3000}"]