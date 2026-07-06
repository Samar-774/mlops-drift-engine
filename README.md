# MLOps & Data Drift Monitoring Engine

An ML system that serves predictions via a REST API, logs every request, and continuously monitors incoming data for statistical drift against the training distribution — with automated alerting and a live observability dashboard.

**Live Demo:** [Streamlit Dashboard](https://mlops-drift-engine.streamlit.app) · [API Docs](https://mlops-drift-engine.onrender.com/docs)

---

## Overview

Most ML tutorials stop at "train a model, expose an endpoint." This project goes further by treating the model as a live, monitored system: every prediction is logged, a background worker periodically compares live traffic against the training baseline using statistical tests, and any detected drift is classified by severity and surfaced through both an alert history and a real-time dashboard.

**Dataset:** [Telco Customer Churn](https://www.kaggle.com/datasets/blastchar/telco-customer-churn) (Kaggle)

**Problem:** Binary classification — predicting customer churn from account and usage features.

---

## System Architecture

The pipeline is designed for robust model serving and asynchronous data drift monitoring. It handles real-time predictions while continuously evaluating statistical drift in the background to ensure model reliability.

- **FastAPI:** Handles HTTP requests for real-time model predictions and serves logs/alerts.
- **Celery & Redis:** Manages asynchronous background tasks, specifically running Kolmogorov-Smirnov (KS) tests and Population Stability Index (PSI) calculations every 120 seconds to detect data drift.
- **PostgreSQL:** Persists prediction logs and generated drift alerts.
- **Streamlit:** Provides a live dashboard for visualizing prediction distributions, drift over time, and active system alerts.

```text
      ┌─────────────┐                      ┌───────────────────────────┐
      │   Client    │                      │    Streamlit Dashboard    │
      └──────┬──────┘                      │     (Streamlit Cloud)     │
             │ HTTP POST                   │ - Live metrics            │
             │ /predict                    │ - Distribution histograms │
             ▼                             │ - Drift-over-time chart   │
  ┌───────────────────────┐                │ - Alert history table     │
  │   FastAPI (Render)    │<───────────────┴───────────────────────────┘
  │                       │   HTTP GET /logs, /alerts
  │  POST /predict        │
  │  GET  /logs           │
  │  GET  /alerts         │
  └─────┬───────────┬─────┘
        │           │
        │           └──────────────────────────┐ Task Queue
        ▼                                      ▼
┌───────────────────┐                ┌──────────────────┐
│    PostgreSQL     │                │  Redis (broker)  │
│                   │                │                  │
│ - prediction_logs │                └─────────┬────────┘
│ - drift_alerts    │                          │
└───────┬───────────┘                          │
        ▲                                      ▼
        │                            ┌───────────────────┐
        │                            │   Celery Worker   │
        │     Saves Alerts & Logs    │   + Celery Beat   │
        └────────────────────────────┤   (every 120s)    │
                                     │   KS Test + PSI   │
                                     └─────────┬─────────┘
                                               │
                                               ▼
                                     ┌───────────────────┐
                                     │   Alert Manager   │
                                     │   Severity: L/M/H │
                                     └───────────────────┘
```

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Model | scikit-learn + joblib | Churn prediction (Logistic Regression pipeline) |
| API | FastAPI + Pydantic | Serve predictions via REST |
| Data | SQLAlchemy + PostgreSQL + Alembic | Log requests, versioned schema migrations |
| Worker | Celery + Redis | Scheduled background drift analysis |
| Alerting | Custom AlertManager | Severity-classified drift alerts (LOW/MEDIUM/HIGH) |
| Infra | Docker Compose | Reproducible multi-service environment |
| Dashboard | Streamlit + Plotly | Real-time observability UI |
| Deployment | Render (API, Postgres, Redis) + Streamlit Cloud (dashboard) | Hosting |

---

## Features

- **Prediction API** — `POST /predict` returns a churn prediction and probability, validated with Pydantic.
- **Request Logging** — every prediction is persisted to PostgreSQL with full feature values and a timestamp.
- **Drift Detection** — a Celery Beat task runs every 120 seconds, comparing live feature distributions against the training baseline using the **Kolmogorov-Smirnov test** and **Population Stability Index (PSI)**.
- **Alerting** — drifted features are classified by severity and written to a `drift_alerts` table, queryable via `GET /alerts` and `GET /alerts/latest`.
- **Dashboard** — a Streamlit app visualizes system health metrics, per-feature drift status, overlapping training-vs-production histograms, a drift-over-time trend chart, and the alert history. Includes a "Send 50 Random Predictions" button to generate live traffic on demand.
- **Fully containerized** — `docker-compose up --build` runs the API, worker, beat scheduler, Redis, and PostgreSQL as a single system.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/predict` | Run a prediction and log the request |
| GET | `/logs?limit=100` | Fetch recent prediction logs |
| GET | `/alerts` | Fetch all drift alerts |
| GET | `/alerts/latest` | Fetch the most recent drift alert |
| GET | `/docs` | Auto-generated OpenAPI documentation |

---

## Running Locally

### Prerequisites
- Docker Desktop
- Python 3.10+ (for running scripts outside containers, e.g. simulation scripts)

### Steps

```powershell
# Clone the repo
git clone https://github.com/Samar-774/mlops-drift-engine.git
cd mlops-drift-engine

# Copy the environment template and fill in values
copy .env.example .env

# Build and start all services
docker-compose up --build
```

Once running:
- API: http://localhost:8000
- API docs: http://localhost:8000/docs
- Dashboard: http://localhost:8501 (if running dashboard via Compose, otherwise `streamlit run dashboard/dashboard.py`)

### Running the dashboard separately (against local venv)

```powershell
.venv\Scripts\activate
streamlit run dashboard/dashboard.py
```

---

## Environment Variables

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `REDIS_URL` | Redis connection string (Celery broker/backend) |
| `POSTGRES_USER` | PostgreSQL username |
| `POSTGRES_PASSWORD` | PostgreSQL password |
| `POSTGRES_DB` | PostgreSQL database name |
| `API_URL` | Base URL the dashboard uses to reach the API |

`.env.example` is committed as a template. `.env` is git-ignored and must never contain real secrets in version control.

---

## Project Structure

```text
mlops-drift-engine/
├── app/
│   ├── main.py           # FastAPI app and routes
│   ├── database.py       # SQLAlchemy engine/session setup
│   ├── models.py         # ORM models: PredictionLog, DriftAlert
│   ├── worker.py         # Celery app, beat schedule, check_drift task
│   └── alerting.py       # AlertManager, severity classification
├── model/
│   ├── train.py          # Training script
│   ├── model.pkl
│   └── training_stats.json
├── dashboard/
│   └── dashboard.py       # Streamlit app
├── alembic/                # DB migrations
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── requirements.txt
└── README.md
```

---

## Deployment

| Component | Platform | Status |
|---|---|---|
| FastAPI | Render | Live |
| PostgreSQL | Render | Live |
| Redis | Render | Live |
| Celery worker + beat | Local only | Not deployed (free-tier hosting limitations) |
| Streamlit dashboard | Streamlit Cloud | Live |

**Note:** Because the Celery worker and beat scheduler run locally rather than in the cloud, drift detection only runs while the local worker is active. The API, database, and dashboard remain fully live and independent of this.

---

## Known Limitations & Next Steps

- **Alert delivery**: alerts are currently persisted to the database and queryable via the API. The `AlertManager` is structured so a Slack (or email/PagerDuty) notification channel can be added by implementing one method, without touching the detection logic.
- **Traffic generation**: the dashboard includes a "Send 50 Random Predictions" control to generate live traffic for demo purposes. A more realistic load/drift simulator (injecting deliberately skewed feature distributions) is a natural next step.
- **Worker deployment**: the Celery worker and beat scheduler run locally against the deployed Postgres/Redis instances rather than being containerized on Render, due to free-tier hosting limits on always-on background processes. The API, database, and dashboard are fully deployed and independent of this.

---

## Key Design Decisions 

- **KS test over comparing means**: the KS test compares full distributions rather than a single summary statistic, catching shifts in variance or shape that a mean comparison would miss.
- **Covariate vs. concept drift**: this system monitors covariate drift (input feature distributions changing). Concept drift — the relationship between inputs and outputs changing — would require monitoring live model accuracy against labeled outcomes, which isn't available in a real-time serving context.
- **Celery + Redis instead of inline checks**: drift analysis involves DB queries and statistical computation across many rows. Running it synchronously inside `/predict` would add latency to every prediction request. Decoupling it into a scheduled background task keeps the API fast.