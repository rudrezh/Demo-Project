# 🚀 AIOps Self-Heal and Log Analysis System

A production-ready, full-stack Kubernetes monitoring platform with:
- **Real-time pod monitoring** — metrics, logs, and status
- **Gemini AI analysis** — automated root cause analysis on error logs
- **Self-healing** — auto-restart/scale pods that breach thresholds
- **Protected pods** — kube-system/monitoring pods are NEVER touched
- **Mock mode** — runs fully without K8s/Prometheus/Loki (great for demos)

---

## 📁 Project Structure

```
aiops-self-heal/
├── backend/                    ← FastAPI (Python 3.11+)
│   ├── main.py                 ← App entry point
│   ├── config.yaml             ← All configuration
│   ├── requirements.txt        ← Python dependencies
│   ├── .env.example            ← Secrets template
│   ├── models/schemas.py       ← Pydantic data models
│   ├── routers/                ← API route handlers
│   │   ├── health.py
│   │   ├── monitoring.py
│   │   └── pods.py
│   ├── services/               ← Core business logic
│   │   ├── monitoring_service.py    ← Main orchestration loop
│   │   ├── kubernetes_service.py   ← K8s client + mock fallback
│   │   ├── prometheus_service.py   ← Metrics collection
│   │   ├── loki_service.py         ← Log collection + filtering
│   │   ├── gemini_service.py       ← AI batch log analysis
│   │   ├── healing_service.py      ← Self-healing logic
│   │   ├── alert_service.py        ← SendGrid email alerts
│   │   └── config_service.py       ← Config loading
│   └── utils/logger.py         ← Structured logging
│
├── frontend/                   ← React + Vite + Tailwind CSS
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── src/
│       ├── App.jsx             ← Root component
│       ├── index.css           ← Global styles + animations
│       ├── components/
│       │   ├── Navbar.jsx           ← Top bar + controls
│       │   ├── StatsBar.jsx         ← Cluster health summary
│       │   ├── PodCard.jsx          ← Pod metric card
│       │   ├── PodDetailModal.jsx   ← Logs + AI + actions modal
│       │   ├── MetricGauge.jsx      ← Animated metric bar
│       │   ├── FilterBar.jsx        ← Search + filter controls
│       │   └── StatusComponents.jsx ← Loading/error/empty states
│       ├── hooks/usePolling.js  ← Live data polling hooks
│       └── utils/
│           ├── api.js           ← Axios client
│           └── helpers.js       ← Format utilities
│
├── docker-compose.yml          ← Run with Docker Compose
└── SETUP_GUIDE.md              ← Detailed setup documentation
```

---

## ⚡ Quick Start (5 Minutes)

### Option A: Local Development (Recommended for first run)

#### 1. Backend Setup

```bash
cd backend

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate          # macOS/Linux
# venv\Scripts\activate           # Windows

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.example .env
# Edit .env with your API keys (optional - works without them in mock mode)

# Start the backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

✅ Backend running at: http://localhost:8000  
✅ API docs at: http://localhost:8000/docs

#### 2. Frontend Setup

```bash
# Open a new terminal
cd frontend

# Install dependencies
npm install

# Copy environment file
cp .env.example .env

# Start the frontend
npm run dev
```

✅ Frontend running at: http://localhost:5173

#### 3. Use the Dashboard

1. Open **http://localhost:5173** in your browser
2. Click **"Start Monitoring"** (top-right button)
3. Wait ~5 seconds for the first cycle
4. Pod cards appear — click any card for details, AI analysis, and logs
5. Dashboard auto-refreshes every 7 seconds

---

### Option B: Docker Compose (Easiest)

```bash
# From project root
docker compose up --build

# Frontend: http://localhost:5173
# Backend:  http://localhost:8000
# API docs: http://localhost:8000/docs
```

---

## 🔑 API Keys (Optional)

The system runs in **mock mode** without any API keys. To enable real services:

### Google Gemini (AI Analysis)
```bash
# 1. Get key at: https://makersuite.google.com/app/apikey
# 2. Add to backend/.env:
GEMINI_API_KEY=AIza...your_key_here
```

### SendGrid (Email Alerts)
```bash
# 1. Get key at: https://app.sendgrid.com/settings/api_keys
# 2. Add to backend/.env:
SENDGRID_API_KEY=SG...your_key_here
# 3. Update config.yaml:
#    sendgrid.from_email: "aiops@yourdomain.com"
#    sendgrid.to_email: "oncall@yourdomain.com"
```

---

## ☸️ Kubernetes Setup (Optional)

Without Kubernetes, the system uses **15 realistic mock pods** including simulated CrashLoopBackOff, high CPU/memory, and healthy pods.

To connect to a real cluster:

```bash
# Verify kubectl access
kubectl get pods --all-namespaces

# The backend auto-detects ~/.kube/config
# Or set explicitly in .env:
# KUBECONFIG=/path/to/kubeconfig
```

---

## 📊 Prometheus + Loki (Optional)

```bash
# Quick install via Helm
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update

helm install monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring --create-namespace

helm install loki grafana/loki-stack \
  --namespace monitoring --set loki.enabled=true --set promtail.enabled=true

# Port-forward for local access
kubectl port-forward -n monitoring svc/monitoring-kube-prometheus-prometheus 9090:9090 &
kubectl port-forward -n monitoring svc/loki 3100:3100 &
```

Then update `backend/config.yaml`:
```yaml
prometheus:
  url: "http://localhost:9090"
loki:
  url: "http://localhost:3100"
```

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/start-monitoring` | Start monitoring loop |
| `POST` | `/api/v1/stop-monitoring` | Stop monitoring loop |
| `GET` | `/api/v1/monitoring-state` | Loop stats + counters |
| `GET` | `/api/v1/pods` | All pods with metrics |
| `GET` | `/api/v1/pod/{namespace}/{name}` | Pod + logs + AI analysis |
| `GET` | `/api/v1/pods/summary` | Quick health counts |

---

## 🛡️ Protected Pods

The following are **NEVER restarted or scaled** by the system:

**Protected Namespaces:** `kube-system`, `monitoring`, `kube-public`

**Protected Keywords:** `prometheus`, `grafana`, `loki`, `etcd`, `coredns`, `kube-proxy`, `apiserver`, `scheduler`, `alertmanager`

Configure in `backend/config.yaml`:
```yaml
protected_namespaces:
  - kube-system
  - monitoring
  - kube-public

protected_pod_keywords:
  - prometheus
  - grafana
  - loki
  # Add your critical services here
```

---

## ⚙️ Configuration Reference

All settings in `backend/config.yaml`:

```yaml
monitoring:
  interval_seconds: 30      # Monitoring cycle frequency

thresholds:
  cpu_percent: 80.0         # CPU% warning threshold
  memory_percent: 85.0      # Memory% warning threshold
  restart_count: 5          # Restart count for auto-heal
  network_errors: 100       # Network error threshold

self_healing:
  enabled: true             # Enable/disable auto-healing
  cooldown_seconds: 300     # Wait between actions (same pod)
  max_restarts_per_hour: 3  # Safety rate limit per pod
```

---

## 🔧 Troubleshooting

**Backend won't start:**
```bash
pip install --upgrade pip
pip install -r requirements.txt
# Check: python --version  (must be 3.11+)
```

**Frontend can't reach backend:**
```bash
curl http://localhost:8000/health   # Verify backend is up
# Check frontend/.env: VITE_API_BASE_URL=http://localhost:8000
```

**No pods showing:**
```bash
# Make sure you clicked "Start Monitoring"
curl -X POST http://localhost:8000/api/v1/start-monitoring
# Without K8s, 15 mock pods load automatically
```

**Port already in use:**
```bash
lsof -i :8000 | grep LISTEN
kill -9 <PID>
```

---

## 🐳 Production Docker Build

```bash
# Backend
cd backend
docker build -t aiops-backend:latest .
docker run -p 8000:8000 --env-file .env aiops-backend:latest

# Frontend
cd frontend
docker build --build-arg VITE_API_BASE_URL=http://your-backend:8000 -t aiops-frontend:latest .
docker run -p 80:80 aiops-frontend:latest
```

---

## 📝 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend framework | FastAPI + Uvicorn |
| Language | Python 3.11+ |
| Async | asyncio + asyncio.gather |
| K8s client | kubernetes-python |
| Metrics | Prometheus (httpx queries) |
| Logs | Grafana Loki (LogQL) |
| AI | Google Gemini API |
| Email | SendGrid |
| Frontend | React 18 + Vite |
| Styling | Tailwind CSS |
| HTTP client | Axios |
| Fonts | Orbitron + JetBrains Mono |
