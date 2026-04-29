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

wait_for_url() {
  local url="$1"
  local label="$2"
  for _ in {1..40}; do
    if curl -fsS "$url" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  echo "Timed out waiting for ${label} at ${url}"
  return 1
}

wait_for_url "http://localhost:${API_PORT}/health" "API"
wait_for_url "http://localhost:${PROMETHEUS_PORT}/-/healthy" "Prometheus"
wait_for_url "http://localhost:${GRAFANA_PORT}/api/health" "Grafana"

echo "--- API /health ---"
curl -sS "http://localhost:${API_PORT}/health"
echo

echo "--- API /metrics (core lines) ---"
curl -sS "http://localhost:${API_PORT}/metrics" | grep -E 'drift_score|accuracy|delayed_label|feature_drift|retraining_trigger_count|data_volume' | head -n 40

echo "--- Prometheus target health ---"
curl -sS "http://localhost:${PROMETHEUS_PORT}/api/v1/targets" | grep -E 'drift-aware-api|health|up' | head -n 20

echo "--- Prometheus alert rule names ---"
curl -sS "http://localhost:${PROMETHEUS_PORT}/api/v1/rules" | grep -E 'HighDriftScore|LowModelAccuracy|DelayedLabelAccuracyDrop|ManyDriftedFeatures' || true

echo "--- Grafana health ---"
curl -sS "http://localhost:${GRAFANA_PORT}/api/health"
echo

echo "Smoke test passed."
