# Production image for TrafficSim Web: one process serves the API, the shared live city
# (WebSocket) and the built frontend. Build context = the repository root, because the
# backend imports the original, unchanged engine from ../TrafficSim.
#
#   docker build -f web/Dockerfile -t trafficsim .
#   docker run -p 8000:8000 -e TRAFFICSIM_HOST_KEY=change-me trafficsim

# ---- 1. build the frontend ------------------------------------------------------------
FROM node:22-alpine AS frontend
WORKDIR /src/web/frontend
COPY web/frontend/package.json web/frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/frontend/ ./
RUN npm run build

# ---- 2. runtime -------------------------------------------------------------------------
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8000 FORWARDED_ALLOW_IPS=*
WORKDIR /app
RUN pip install --no-cache-dir "fastapi>=0.115" "uvicorn[standard]>=0.30" "pydantic>=2.7"
COPY TrafficSim/ TrafficSim/
COPY web/backend/app/ web/backend/app/
COPY --from=frontend /src/web/frontend/dist/ web/frontend/dist/
RUN useradd --create-home --uid 10001 app && chown -R app /app
USER app
WORKDIR /app/web/backend
EXPOSE 8000
# Exactly one worker: the live city lives in this process's memory (see docs/REALTIME.md).
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --workers 1 --proxy-headers --ws-max-size 65536"]
