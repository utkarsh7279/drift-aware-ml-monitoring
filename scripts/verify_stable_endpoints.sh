#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -f .env ]]; then
  echo "Missing .env."
  exit 1
fi

while IFS='=' read -r key value; do
  [[ -z "${key}" || "${key}" =~ ^# ]] && continue
  export "${key}=${value}"
done < .env

if [[ -z "${CLOUDFLARE_API_HOSTNAME:-}" || -z "${CLOUDFLARE_GRAFANA_HOSTNAME:-}" ]]; then
  echo "Missing stable hostnames in .env"
  echo "Set CLOUDFLARE_API_HOSTNAME and CLOUDFLARE_GRAFANA_HOSTNAME"
  exit 1
fi

echo "--- Stable API health ---"
curl -sS "https://${CLOUDFLARE_API_HOSTNAME}/health"
echo

echo "--- Stable Grafana health ---"
curl -sS "https://${CLOUDFLARE_GRAFANA_HOSTNAME}/api/health"
echo

echo "Stable endpoint verification passed."
