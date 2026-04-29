#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Created .env from .env.example"
fi

while IFS='=' read -r key value; do
  [[ -z "${key}" || "${key}" =~ ^# ]] && continue
  export "${key}=${value}"
done < .env

docker compose up -d --build

echo
echo "Deployment complete."
echo "API:          http://localhost:${API_PORT}"
echo "Swagger:      http://localhost:${API_PORT}/docs"
echo "Prometheus:   http://localhost:${PROMETHEUS_PORT}"
echo "Alertmanager: http://localhost:${ALERTMANAGER_PORT}"
echo "Grafana:      http://localhost:${GRAFANA_PORT}"
echo "Grafana user: ${GRAFANA_ADMIN_USER}"
echo "Grafana pass: ${GRAFANA_ADMIN_PASSWORD}"

docker compose ps
