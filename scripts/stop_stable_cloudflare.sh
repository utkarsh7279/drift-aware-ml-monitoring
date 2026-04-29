#!/usr/bin/env bash
set -euo pipefail

docker rm -f drift_api_stable_tunnel drift_grafana_stable_tunnel >/dev/null 2>&1 || true

echo "Stable Cloudflare tunnels stopped."
