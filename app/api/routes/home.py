"""Responsive landing page for the monitoring pipeline."""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter()


def build_homepage_html() -> str:
    """Return the HTML for the public project landing page."""
    return """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="description" content="Drift-aware monitoring and retraining pipeline dashboard." />
  <title>Drift-Aware ML Monitoring Pipeline</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #08111f;
      --panel: rgba(12, 22, 39, 0.88);
      --panel-strong: #0f1b31;
      --text: #eaf2ff;
      --muted: #a7b4c8;
      --accent: #5eead4;
      --accent-2: #60a5fa;
      --border: rgba(148, 163, 184, 0.18);
      --shadow: 0 24px 80px rgba(0, 0, 0, 0.32);
    }

    * {
      box-sizing: border-box;
      font-family: inherit;
    }

    html {
      scroll-behavior: smooth;
    }

    body {
      margin: 0;
      min-height: 100vh;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      font-weight: 400;
      font-size: 1rem;
      color: var(--text);
      background:
        radial-gradient(circle at top left, rgba(96, 165, 250, 0.34), transparent 28%),
        radial-gradient(circle at 85% 15%, rgba(94, 234, 212, 0.22), transparent 24%),
        linear-gradient(180deg, #07101d 0%, #09111d 48%, #050913 100%);
    }

    a {
      color: inherit;
      text-decoration: none;
    }

    .shell {
      width: min(1120px, calc(100% - 32px));
      margin: 0 auto;
      padding: 24px 0 40px;
    }

    .hero {
      position: relative;
      overflow: hidden;
      border: 1px solid var(--border);
      background: linear-gradient(180deg, rgba(15, 27, 49, 0.96), rgba(10, 18, 32, 0.96));
      border-radius: 28px;
      box-shadow: var(--shadow);
      padding: 28px;
    }

    .hero::before {
      content: "";
      position: absolute;
      inset: -40% auto auto -15%;
      width: 320px;
      height: 320px;
      border-radius: 50%;
      background: radial-gradient(circle, rgba(94, 234, 212, 0.18), transparent 65%);
      pointer-events: none;
    }

    .topline {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
      flex-wrap: wrap;
      margin-bottom: 28px;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
      font-weight: 700;
      font-size: 1rem;
      letter-spacing: 0.01em;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    .brand-mark {
      display: grid;
      place-items: center;
      width: 44px;
      height: 44px;
      border-radius: 14px;
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      color: #05111b;
      font-weight: 900;
      box-shadow: 0 12px 32px rgba(96, 165, 250, 0.22);
    }

    .pill {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 10px 14px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: rgba(11, 20, 35, 0.7);
      color: var(--muted);
      font-size: 0.92rem;
      font-weight: 500;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    .hero-grid {
      display: grid;
      grid-template-columns: minmax(0, 1.45fr) minmax(280px, 0.85fr);
      gap: 22px;
      align-items: start;
    }

    h1 {
      margin: 0 0 16px;
      font-size: clamp(2.2rem, 5vw, 4.6rem);
      font-weight: 700;
      line-height: 0.95;
      letter-spacing: -0.05em;
      max-width: 10ch;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    .lede {
      max-width: 62ch;
      margin: 0 0 24px;
      color: var(--muted);
      font-size: clamp(1rem, 2vw, 1.12rem);
      font-weight: 400;
      line-height: 1.72;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    .actions {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin-bottom: 22px;
    }

    .button {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 48px;
      padding: 0 18px;
      border-radius: 14px;
      font-weight: 700;
      font-size: 1rem;
      border: 1px solid transparent;
      transition: transform 160ms ease, border-color 160ms ease, background 160ms ease;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    .button:hover {
      transform: translateY(-1px);
    }

    .button.primary {
      background: linear-gradient(135deg, var(--accent), #8bffd9);
      color: #05111b;
    }

    .button.secondary {
      border-color: var(--border);
      background: rgba(255, 255, 255, 0.03);
      color: var(--text);
    }

    .stats {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
    }

    .stat-card, .feature-card, .panel {
      border: 1px solid var(--border);
      background: rgba(7, 14, 26, 0.62);
      backdrop-filter: blur(10px);
      border-radius: 20px;
    }

    .stat-card {
      padding: 18px;
    }

    .stat-value {
      display: block;
      font-size: 1.65rem;
      font-weight: 800;
      margin-bottom: 6px;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    .stat-label {
      color: var(--muted);
      line-height: 1.5;
      font-size: 0.96rem;
      font-weight: 400;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    .section {
      margin-top: 18px;
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 16px;
    }

    .feature-card {
      padding: 20px;
      min-height: 176px;
    }

    .feature-card h2,
    .panel h2 {
      margin: 0 0 10px;
      font-size: 1.05rem;
      font-weight: 700;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    .feature-card p,
    .panel p,
    .panel li {
      margin: 0;
      color: var(--muted);
      line-height: 1.65;
      font-weight: 400;
      font-size: 0.95rem;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    .panel {
      margin-top: 16px;
      padding: 20px;
    }

    .endpoints {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
      margin-top: 12px;
    }

    .endpoint {
      padding: 14px 16px;
      border-radius: 16px;
      background: rgba(255, 255, 255, 0.03);
      border: 1px solid var(--border);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    .endpoint strong {
      display: block;
      margin-bottom: 6px;
      color: var(--text);
      font-weight: 700;
      font-size: 0.98rem;
    }

    .footer {
      padding: 18px 6px 0;
      color: var(--muted);
      font-size: 0.95rem;
      text-align: center;
      font-weight: 400;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    @media (max-width: 920px) {
      .hero-grid,
      .section,
      .endpoints {
        grid-template-columns: 1fr;
      }

      .stats {
        grid-template-columns: 1fr 1fr;
      }
    }

    @media (max-width: 640px) {
      .shell {
        width: min(100% - 20px, 1120px);
        padding-top: 10px;
      }

      .hero {
        padding: 20px;
        border-radius: 22px;
      }

      .stats {
        grid-template-columns: 1fr;
      }

      .button {
        width: 100%;
      }

      .actions {
        flex-direction: column;
      }
    }
  </style>
</head>
<body>
  <main class="shell">
    <section class="hero" aria-labelledby="page-title">
      <div class="topline">
        <div class="brand">
          <div class="brand-mark">DA</div>
          <div>
            <div>Drift-Aware ML Monitoring Pipeline</div>
            <div class="pill">Always-on monitoring, retraining, and observability</div>
          </div>
        </div>
        <a class="pill" href="/docs">Open API docs</a>
      </div>

      <div class="hero-grid">
        <div>
          <h1 id="page-title">Monitor drift. Retrain automatically. Stay online.</h1>
          <p class="lede">
            This deployment exposes a mobile-friendly landing page, API health checks,
            drift metrics, and observability endpoints so the system can be used as a
            real web app instead of a terminal-bound local stack.
          </p>
          <div class="actions">
            <a class="button primary" href="/docs">Explore API docs</a>
            <a class="button secondary" href="/health">Check health</a>
          </div>
        </div>

        <div class="stats" aria-label="Deployment highlights">
          <div class="stat-card">
            <span class="stat-value">24/7</span>
            <span class="stat-label">Designed for hosted deployment instead of a local terminal session.</span>
          </div>
          <div class="stat-card">
            <span class="stat-value">Mobile</span>
            <span class="stat-label">Responsive layout for phones, tablets, and desktop browsers.</span>
          </div>
          <div class="stat-card">
            <span class="stat-value">API</span>
            <span class="stat-label">Health, metrics, drift, and retraining endpoints are available.</span>
          </div>
          <div class="stat-card">
            <span class="stat-value">Grafana</span>
            <span class="stat-label">Provisioned observability dashboards for operational monitoring.</span>
          </div>
        </div>
      </div>
    </section>

    <section class="section" aria-label="Key capabilities">
      <article class="feature-card">
        <h2>Monitoring</h2>
        <p>Tracks drift score, feature-level diagnostics, data volume, and model accuracy through Prometheus metrics.</p>
      </article>
      <article class="feature-card">
        <h2>Retraining</h2>
        <p>Queues retraining jobs asynchronously and supports synchronous retraining for local debugging.</p>
      </article>
      <article class="feature-card">
        <h2>Observability</h2>
        <p>Includes Grafana dashboards, Alertmanager rules, and optional OpenTelemetry tracing for end-to-end visibility.</p>
      </article>
    </section>

    <section class="panel" aria-label="Useful endpoints">
      <h2>Useful endpoints</h2>
      <p>Use these links after deployment to verify the app and its monitoring surfaces.</p>
      <div class="endpoints">
        <div class="endpoint">
          <strong><a href="/health">/health</a></strong>
          <span>Basic liveness check for uptime monitoring.</span>
        </div>
        <div class="endpoint">
          <strong><a href="/metrics">/metrics</a></strong>
          <span>Prometheus exposition endpoint with current gauges.</span>
        </div>
        <div class="endpoint">
          <strong><a href="/drift">/drift</a></strong>
          <span>Current drift snapshot and feature diagnostics.</span>
        </div>
        <div class="endpoint">
          <strong><a href="/docs">/docs</a></strong>
          <span>Interactive Swagger UI for API exploration.</span>
        </div>
      </div>
    </section>

    <div class="footer">
      Built for cloud hosting, mobile browsing, and continuous monitoring.
    </div>
  </main>
</body>
</html>
    """.strip()


@router.get("/", include_in_schema=False, response_class=HTMLResponse)
def home() -> HTMLResponse:
    """Return the public landing page."""
    return HTMLResponse(content=build_homepage_html())