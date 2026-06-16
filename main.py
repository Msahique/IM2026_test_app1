"""
IM Test Application 1 — Service Consumer

How App1 talks to its Security Gateway (SS1):
──────────────────────────────────────────────
1. DISCOVER  →  GET  /api/im/services          (what services can I use?)
2. CALL      →  GET  /api/im/request
                     Header: X-IM-Service: <service_code>

App1 never knows SS2's address or App2's URL.
The security gateway handles all routing.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from datetime import datetime
import os
import requests as http_client

app = FastAPI(
    title="IM Test App 1 (Consumer)",
    description="Service consumer — talks to SS1 to invoke remote services",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

APP_NAME = "TestApp1"
SS1_URL  = os.environ.get("SS1_URL", "http://localhost:8000")


# ──────────────────────────────────────────────
#  App's own endpoints
# ──────────────────────────────────────────────

@app.get("/health")
def health():
    return {"app": APP_NAME, "status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/info")
def info():
    return {"app": APP_NAME, "timestamp": datetime.now().isoformat()}


# ──────────────────────────────────────────────
#  Step 1: Discover available services via SS1
# ──────────────────────────────────────────────

@app.get("/discover-services")
def discover_services():
    try:
        response = http_client.get(f"{SS1_URL}/api/im/services", timeout=10)
        data = response.json()
        return {
            "from": APP_NAME,
            "asking_gateway": SS1_URL,
            "available_services": data.get("services", []),
            "total": data.get("total_services", 0),
            "usage": "Use service_code from this list in /call-service?service_code=..."
        }
    except http_client.exceptions.ConnectionError:
        return {"error": f"Cannot connect to SS1 at {SS1_URL}. Is it running?"}
    except Exception as e:
        return {"error": str(e)}


# ──────────────────────────────────────────────
#  Step 2: Call a service via SS1
# ──────────────────────────────────────────────

@app.get("/call-service")
def call_service(service_code: str):
    try:
        response = http_client.get(
            f"{SS1_URL}/api/im/request",
            headers={"X-IM-Service": service_code},
            timeout=30
        )
        return {
            "from":         APP_NAME,
            "service_code": service_code,
            "route":        f"{APP_NAME} → SS1 [gateway] → SS2 [gateway] → provider app",
            "http_status":  response.status_code,
            "response":     response.json()
        }
    except http_client.exceptions.ConnectionError:
        return {"error": f"Cannot connect to SS1 at {SS1_URL}"}
    except Exception as e:
        return {"error": str(e)}


@app.get("/call-remote-info")
def call_remote_info():
    return call_service("APP2_INFO")


@app.get("/call-remote-health")
def call_remote_health():
    return call_service("APP2_HEALTH")


# ──────────────────────────────────────────────
#  UI — HTML dashboard
# ──────────────────────────────────────────────

@app.get("/ui", response_class=HTMLResponse)
def ui():
    html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>TestApp1 — Service Consumer</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }

    body {
      font-family: 'Segoe UI', system-ui, sans-serif;
      background: #0f172a;
      color: #e2e8f0;
      min-height: 100vh;
      padding: 24px;
    }

    header {
      display: flex;
      align-items: center;
      gap: 16px;
      margin-bottom: 32px;
      padding-bottom: 20px;
      border-bottom: 1px solid #1e293b;
    }
    .app-badge {
      background: #3b82f6;
      color: #fff;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: .08em;
      text-transform: uppercase;
      padding: 4px 10px;
      border-radius: 20px;
    }
    header h1 { font-size: 22px; font-weight: 700; }
    header p  { font-size: 13px; color: #64748b; margin-top: 2px; }

    .grid {
      display: grid;
      grid-template-columns: 360px 1fr;
      gap: 20px;
      align-items: start;
    }

    .card {
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 12px;
      padding: 20px;
    }
    .card-title {
      font-size: 13px;
      font-weight: 600;
      color: #94a3b8;
      text-transform: uppercase;
      letter-spacing: .06em;
      margin-bottom: 16px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .dot { width: 8px; height: 8px; border-radius: 50%; background: #22c55e; }
    .dot.orange { background: #f97316; }

    /* Gateway config */
    .config-row {
      display: flex;
      gap: 8px;
      margin-bottom: 16px;
    }
    input[type="text"] {
      flex: 1;
      background: #0f172a;
      border: 1px solid #334155;
      color: #e2e8f0;
      border-radius: 8px;
      padding: 8px 12px;
      font-size: 13px;
      outline: none;
    }
    input[type="text"]:focus { border-color: #3b82f6; }

    /* Buttons */
    .btn {
      padding: 8px 16px;
      border-radius: 8px;
      border: none;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      transition: opacity .15s;
      white-space: nowrap;
    }
    .btn:hover { opacity: .85; }
    .btn:disabled { opacity: .4; cursor: default; }
    .btn-blue   { background: #3b82f6; color: #fff; }
    .btn-green  { background: #22c55e; color: #0f172a; }
    .btn-ghost  { background: #334155; color: #e2e8f0; }
    .btn-full   { width: 100%; padding: 10px; font-size: 14px; }

    /* Service list */
    #service-list { display: flex; flex-direction: column; gap: 8px; }

    .svc-item {
      display: flex;
      align-items: center;
      gap: 10px;
      background: #0f172a;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 10px 14px;
      cursor: pointer;
      transition: border-color .15s, background .15s;
      position: relative;
    }
    .svc-item:hover               { border-color: #3b82f6; background: #0d1e38; }
    .svc-item.selected            { border-color: #3b82f6; background: #0d1e38; }
    .svc-item.selected::after     {
      content: '✓';
      position: absolute;
      right: 12px;
      color: #3b82f6;
      font-weight: 700;
    }
    .svc-code {
      font-size: 13px;
      font-weight: 700;
      color: #f8fafc;
      font-family: monospace;
    }
    .svc-name  { font-size: 12px; color: #64748b; }
    .svc-badge {
      font-size: 10px;
      font-weight: 700;
      background: #0f172a;
      border: 1px solid #334155;
      color: #94a3b8;
      padding: 2px 8px;
      border-radius: 20px;
      margin-left: auto;
      margin-right: 20px;
    }

    /* Right panel */
    .right-panel { display: flex; flex-direction: column; gap: 16px; }

    .selected-service-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      background: #0d1e38;
      border: 1px solid #3b82f6;
      border-radius: 8px;
      padding: 10px 16px;
    }
    .selected-label { font-size: 12px; color: #64748b; }
    .selected-code  { font-size: 15px; font-weight: 700; color: #60a5fa; font-family: monospace; }

    /* Route trace */
    .route-trace {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 12px;
      color: #64748b;
      flex-wrap: wrap;
    }
    .route-node {
      background: #0f172a;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 4px 10px;
      color: #94a3b8;
      font-family: monospace;
      font-size: 11px;
    }
    .route-arrow { color: #3b82f6; font-size: 14px; }

    /* Response box */
    .response-box {
      background: #020817;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 16px;
      min-height: 220px;
      font-family: 'Cascadia Code', 'Fira Code', monospace;
      font-size: 13px;
      line-height: 1.7;
      white-space: pre-wrap;
      overflow-x: auto;
      color: #94a3b8;
    }

    .status-pill {
      display: inline-block;
      padding: 2px 10px;
      border-radius: 20px;
      font-size: 11px;
      font-weight: 700;
    }
    .pill-200 { background: #14532d; color: #4ade80; }
    .pill-err { background: #450a0a; color: #f87171; }

    .spinner {
      display: inline-block;
      width: 14px; height: 14px;
      border: 2px solid #334155;
      border-top-color: #3b82f6;
      border-radius: 50%;
      animation: spin .7s linear infinite;
      vertical-align: middle;
      margin-right: 6px;
    }
    @keyframes spin { to { transform: rotate(360deg); } }

    .empty-state {
      text-align: center;
      padding: 40px 20px;
      color: #475569;
    }
    .empty-state .icon { font-size: 36px; margin-bottom: 10px; }
    .empty-state p     { font-size: 13px; }

    .meta-row {
      display: flex;
      align-items: center;
      gap: 12px;
      font-size: 12px;
      color: #64748b;
    }

    @media (max-width: 768px) {
      .grid { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>

<header>
  <div>
    <div style="display:flex;align-items:center;gap:10px;">
      <h1>TestApp1</h1>
      <span class="app-badge">Consumer</span>
    </div>
    <p>Service Consumer &mdash; communicates via Security Gateway (SS1)</p>
  </div>
</header>

<div class="grid">

  <!-- LEFT: Service Discovery -->
  <div style="display:flex;flex-direction:column;gap:16px;">

    <div class="card">
      <div class="card-title"><span class="dot orange"></span>Gateway</div>
      <div class="config-row">
        <input type="text" id="gw-url" value="http://localhost:8000" placeholder="SS1 URL">
        <button class="btn btn-ghost" onclick="discoverServices()">Discover</button>
      </div>
      <div style="font-size:12px;color:#475569;">
        App1 sends all requests through this security gateway.
      </div>
    </div>

    <div class="card">
      <div class="card-title" style="justify-content:space-between;">
        <span style="display:flex;align-items:center;gap:8px;"><span class="dot"></span>Available Services</span>
        <span id="svc-count" style="font-size:12px;color:#475569;text-transform:none;letter-spacing:0;"></span>
      </div>
      <div id="service-list">
        <div class="empty-state">
          <div class="icon">🔍</div>
          <p>Click <strong>Discover</strong> to load<br>services from the gateway.</p>
        </div>
      </div>
    </div>

  </div>

  <!-- RIGHT: Call & Response -->
  <div class="right-panel">

    <div class="card">
      <div class="card-title"><span class="dot"></span>Selected Service</div>
      <div id="selected-bar" style="color:#475569;font-size:13px;padding:6px 0;">
        No service selected — click one on the left.
      </div>
    </div>

    <div class="card">
      <div class="card-title"><span class="dot"></span>Request Route</div>
      <div class="route-trace">
        <span class="route-node">TestApp1 :7001</span>
        <span class="route-arrow">→</span>
        <span class="route-node">SS1 :8000  /api/im/request</span>
        <span class="route-arrow">→</span>
        <span class="route-node">SS2 :8001  /api/im/forward</span>
        <span class="route-arrow">→</span>
        <span class="route-node">Provider App</span>
      </div>
    </div>

    <div class="card">
      <div class="card-title" style="justify-content:space-between;">
        <span style="display:flex;align-items:center;gap:8px;"><span class="dot"></span>Response</span>
        <div id="resp-meta" class="meta-row"></div>
      </div>

      <button id="call-btn" class="btn btn-green btn-full"
              onclick="callService()" disabled>
        Call Service
      </button>

      <div style="margin-top:14px;">
        <div class="response-box" id="response-box">
<span style="color:#334155">// Response will appear here after calling a service.</span>
        </div>
      </div>
    </div>

  </div>
</div>

<script>
  let selectedCode = null;

  async function discoverServices() {
    const gwUrl = document.getElementById('gw-url').value.trim();
    const list  = document.getElementById('service-list');
    list.innerHTML = '<div style="color:#64748b;font-size:13px;padding:8px 0;"><span class="spinner"></span> Discovering services...</div>';

    try {
      const r    = await fetch(`/discover-services-from?gw=${encodeURIComponent(gwUrl)}`);
      const data = await r.json();
      const svcs = data.available_services || [];

      document.getElementById('svc-count').textContent =
        svcs.length ? `${svcs.length} service${svcs.length > 1 ? 's' : ''}` : '';

      if (!svcs.length) {
        list.innerHTML = `<div class="empty-state"><div class="icon">⚠️</div><p>No services found.<br>Register services in SS1's routing table first.</p></div>`;
        return;
      }

      list.innerHTML = '';
      svcs.forEach(s => {
        const el = document.createElement('div');
        el.className = 'svc-item' + (s.service_code === selectedCode ? ' selected' : '');
        el.dataset.code = s.service_code;
        el.innerHTML = `
          <div>
            <div class="svc-code">${s.service_code}</div>
            <div class="svc-name">${s.service_name || ''}</div>
          </div>
          <span class="svc-badge">${s.type || s.service_type || 'REST'}</span>`;
        el.onclick = () => selectService(s);
        list.appendChild(el);
      });

    } catch(e) {
      list.innerHTML = `<div class="empty-state"><div class="icon">❌</div><p>Cannot reach SS1.<br><small>${e.message}</small></p></div>`;
    }
  }

  function selectService(s) {
    selectedCode = s.service_code;

    document.querySelectorAll('.svc-item').forEach(el => {
      el.classList.toggle('selected', el.dataset.code === selectedCode);
    });

    document.getElementById('selected-bar').innerHTML = `
      <div class="selected-service-bar">
        <div>
          <div class="selected-label">Service Code</div>
          <div class="selected-code">${s.service_code}</div>
        </div>
        <div style="text-align:right;">
          <div class="selected-label">${s.service_name || ''}</div>
          <div style="font-size:11px;color:#475569;margin-top:2px;">
            ${s.provider_entity ? 'Provider: ' + s.provider_entity : ''} ${s.provider_app ? '/ ' + s.provider_app : ''}
          </div>
        </div>
      </div>`;

    document.getElementById('call-btn').disabled = false;
    document.getElementById('response-box').innerHTML =
      '<span style="color:#334155">// Press Call Service to invoke ' + s.service_code + '</span>';
    document.getElementById('resp-meta').innerHTML = '';
  }

  async function callService() {
    if (!selectedCode) return;

    const btn = document.getElementById('call-btn');
    const box = document.getElementById('response-box');
    const meta = document.getElementById('resp-meta');

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Calling...';
    box.innerHTML  = '<span style="color:#334155">// Sending request through gateway...</span>';
    meta.innerHTML = '';

    const t0 = performance.now();

    try {
      const r    = await fetch(`/call-service?service_code=${encodeURIComponent(selectedCode)}`);
      const data = await r.json();
      const ms   = Math.round(performance.now() - t0);

      const status = data.http_status || (data.error ? 500 : 200);
      const pillClass = status >= 200 && status < 300 ? 'pill-200' : 'pill-err';

      meta.innerHTML = `
        <span class="status-pill ${pillClass}">HTTP ${status}</span>
        <span>${ms} ms</span>
        <span>${new Date().toLocaleTimeString()}</span>`;

      box.textContent = JSON.stringify(data, null, 2);

      // Syntax-colour keys vs values (simple)
      box.innerHTML = syntaxHL(JSON.stringify(data, null, 2));

    } catch(e) {
      meta.innerHTML = `<span class="status-pill pill-err">ERROR</span>`;
      box.textContent = e.message;
    } finally {
      btn.disabled = false;
      btn.innerHTML = 'Call Service';
    }
  }

  function syntaxHL(json) {
    return json
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?)/g, m => {
        let cls = 'color:#a3e635';           // number
        if (/^"/.test(m)) {
          cls = /:$/.test(m) ? 'color:#7dd3fc' : 'color:#fde68a';  // key / string
        } else if (/true|false/.test(m)) {
          cls = 'color:#f0abfc';
        } else if (/null/.test(m)) {
          cls = 'color:#94a3b8';
        }
        return `<span style="${cls}">${m}</span>`;
      });
  }

  // Auto-discover on load
  window.addEventListener('load', discoverServices);
</script>
</body>
</html>"""
    return HTMLResponse(content=html)


@app.get("/discover-services-from")
def discover_services_from(gw: str = SS1_URL):
    """Discover services from a given gateway URL (used by the UI)."""
    try:
        response = http_client.get(f"{gw}/api/im/services", timeout=10)
        data = response.json()
        return {
            "from": APP_NAME,
            "asking_gateway": gw,
            "available_services": data.get("services", []),
            "total": data.get("total_services", 0),
        }
    except http_client.exceptions.ConnectionError:
        return {"error": f"Cannot connect to gateway at {gw}", "available_services": []}
    except Exception as e:
        return {"error": str(e), "available_services": []}


if __name__ == "__main__":
    import uvicorn
    print("=" * 55)
    print("  IM Test App 1 (Consumer)  |  port 7001")
    print(f"  Security Gateway: {SS1_URL}")
    print("=" * 55)
    print("  UI  : http://localhost:7001/ui")
    print("  API : GET /discover-services")
    print("        GET /call-service?service_code=APP2_INFO")
    print("=" * 55)
    uvicorn.run(app, host="0.0.0.0", port=7001)
