#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -f .env ]]; then
  echo "Missing .env. Run scripts/deploy_local.sh first."
  exit 1
fi

while IFS='=' read -r key value; do
  [[ -z "${key}" || "${key}" =~ ^# ]] && continue
  export "${key}=${value}"
done < .env

docker rm -f drift_api_tunnel drift_grafana_tunnel >/dev/null 2>&1 || true

docker run -d --name drift_api_tunnel cloudflare/cloudflared:latest \
  tunnel --no-autoupdate --url "http://host.docker.internal:${API_PORT}" >/dev/null

docker run -d --name drift_grafana_tunnel cloudflare/cloudflared:latest \
  tunnel --no-autoupdate --url "http://host.docker.internal:${GRAFANA_PORT}" >/dev/null

extract_url() {
  local name="$1"
  local url=""
  for _ in {1..30}; do
    url="$(docker logs "$name" 2>&1 | grep -Eo 'https://[-a-zA-Z0-9]+\.trycloudflare\.com' | head -n 1 || true)"
    if [[ -n "$url" ]]; then
      echo "$url"
      return 0
    fi
    sleep 1
  done
  return 1
}

echo "Waiting for Cloudflare quick tunnel URLs..."
api_url="$(extract_url drift_api_tunnel || true)"
grafana_url="$(extract_url drift_grafana_tunnel || true)"

if [[ -z "$api_url" || -z "$grafana_url" ]]; then
  echo "Tunnel started, but URLs were not discovered yet."
  echo "Use: docker logs drift_api_tunnel"
  echo "Use: docker logs drift_grafana_tunnel"
  exit 1
fi

echo "Public API URL: $api_url"
echo "Public Grafana URL: $grafana_url"
echo "Grafana user: ${GRAFANA_ADMIN_USER}"
echo "Grafana pass: ${GRAFANA_ADMIN_PASSWORD}"
