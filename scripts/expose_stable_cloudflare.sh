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

if [[ -z "${CLOUDFLARE_API_TUNNEL_TOKEN:-}" || -z "${CLOUDFLARE_GRAFANA_TUNNEL_TOKEN:-}" ]]; then
  echo "Missing Cloudflare tunnel token(s) in .env"
  echo "Set CLOUDFLARE_API_TUNNEL_TOKEN and CLOUDFLARE_GRAFANA_TUNNEL_TOKEN"
  exit 1
fi

docker rm -f drift_api_stable_tunnel drift_grafana_stable_tunnel >/dev/null 2>&1 || true

docker run -d --name drift_api_stable_tunnel --restart unless-stopped \
  cloudflare/cloudflared:latest \
  tunnel --no-autoupdate run --token "$CLOUDFLARE_API_TUNNEL_TOKEN" >/dev/null

docker run -d --name drift_grafana_stable_tunnel --restart unless-stopped \
  cloudflare/cloudflared:latest \
  tunnel --no-autoupdate run --token "$CLOUDFLARE_GRAFANA_TUNNEL_TOKEN" >/dev/null

echo "Stable Cloudflare tunnels started."
if [[ -n "${CLOUDFLARE_API_HOSTNAME:-}" ]]; then
  echo "Public API URL: https://${CLOUDFLARE_API_HOSTNAME}"
fi
if [[ -n "${CLOUDFLARE_GRAFANA_HOSTNAME:-}" ]]; then
  echo "Public Grafana URL: https://${CLOUDFLARE_GRAFANA_HOSTNAME}"
fi

echo "Use scripts/verify_stable_endpoints.sh to validate reachability."
