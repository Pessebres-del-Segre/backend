FROM node:22-bookworm-slim AS build
WORKDIR /web
ENV NG_CLI_ANALYTICS=false
COPY --from=repte package.json package-lock.json ./
RUN --mount=type=secret,id=ca,target=/etc/ssl/certs/ca-certificates.crt NODE_EXTRA_CA_CERTS=/etc/ssl/certs/ca-certificates.crt npm ci --no-audit --no-fund
COPY --from=repte angular.json tsconfig*.json ./
COPY --from=repte public ./public
COPY --from=repte src ./src
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV NADAL_DB=/data/nadal.sqlite NADAL_WEB=/app/web PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN --mount=type=secret,id=ca,target=/etc/ssl/certs/ca-certificates.crt pip install --no-cache-dir -r requirements.txt && install -d -o 10001 -g 10001 /data
COPY --chmod=0644 server.py .
COPY --from=build /web/dist/repte-pessebre-frontend/browser ./web
USER 10001:10001
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/nadal/botigues', timeout=3).close()"]
CMD ["python", "-m", "uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8765", "--no-access-log"]
