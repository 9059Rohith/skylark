FROM node:22-bookworm-slim AS web
WORKDIR /build
COPY frontend/package*.json ./
RUN --mount=type=cache,target=/root/.npm npm ci --no-audit --no-fund
COPY frontend/ ./
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM python:3.11-slim-bookworm AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends libstdc++6 ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=web /usr/local/bin/node /usr/local/bin/node
WORKDIR /app
COPY backend/requirements-prod.txt ./requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt dnspython==2.8.0
COPY backend/app ./backend/app
COPY --from=web /build/.next/standalone ./web
COPY --from=web /build/.next/static ./web/.next/static
COPY deployment/huggingface/start.py ./start.py
RUN useradd --uid 1000 --create-home app && chown -R app:app /app
ENV HOME=/home/app NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/backend PORT=7860 BACKEND_URL=http://127.0.0.1:8000 HOSTNAME=0.0.0.0
USER app
EXPOSE 7860
CMD ["python", "start.py"]
