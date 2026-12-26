# ORION — AI-Powered Data Storytelling and Analytical Intelligence Agent

**Tagline:** *Connecting the dots. Revealing the unseen.*

ORION is a production-oriented FastAPI backend that automatically ingests datasets, profiles data quality, executes configurable versioned cleaning pipelines, runs statistical and pattern discovery engines, generates interactive Plotly visualizations, answers natural-language questions via Groq (with a deterministic local fallback), synthesizes multi-style data stories, trains and compares ML & time-series forecasting models, performs comparative analytics, and exports editorial-grade ReportLab PDF reports.

---

## Architecture Overview

```text
backend/
├── app/
│   ├── main.py                # FastAPI entrypoint, CORS, middleware, lifespan DB init
│   ├── config.py              # Pydantic Settings, Groq model capability validation, path safety
│   ├── database.py            # SQLAlchemy 2.0 engine (SQLite + WAL/FKs, PostgreSQL-ready)
│   ├── dependencies.py        # JWT Bearer authentication dependency
│   ├── models/                # 15 SQLAlchemy ORM tables
│   ├── schemas/               # Request/response Pydantic v2 validation schemas
│   ├── repositories/          # Data access layer with ownership isolation
│   ├── routers/               # 13 modular REST API routers under /api/v1
│   ├── services/              # Profiling, cleaning, stats, anomalies, trends, storytelling, ML, PDF
│   ├── ai/                    # Intent analyzer, query planner, Pydantic validator, Pandas executor, narrator
│   ├── ml/                    # Leakage-free preprocessing, regression, classification, forecasting, registry
│   ├── middleware/            # Structured logging, sliding-window rate limit, timeout, error envelope
│   └── utils/                 # Argon2/JWT security, file validation, JSON-safe DF helpers, background jobs
├── docs/                      # Schema ER diagram & Frontend Integration Guide
├── samples/                   # 5 synthetic demonstration datasets + generator script
├── storage/                   # Isolated uploads, processed versions, reports, and ML artifacts
├── tests/                     # Comprehensive automated Pytest suite
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Key Capabilities

1. **Authentication & User Isolation:** Registration, login, Argon2id password hashing, JWT Bearer auth, user preferences, and strict ownership validation across datasets, conversations, ML models, comparisons, and reports.
2. **Dataset Engine:** CSV, Excel (`.xlsx`), JSON, and TSV uploads; automatic semantic type detection (`numerical`, `categorical`, `boolean`, `datetime`), identifier flagging, invalid/inconsistent value checks, transparent `0–100` quality scoring, paginated/filtered preview, renaming, and download.
3. **Versioned Data Cleaning:** Immutable `v1` original files + `v2+` processed versions; preview before applying; deduplication, mean/median/mode/ffill/bfill imputation, row dropping, type casting, date normalization, whitespace/placeholder cleanup, categorical normalization, scaling, encoding, IQR/Z-score outlier treatment, column drop/rename, and automated recommendations.
4. **Automated Statistical & Pattern Discovery:** Mean, median, mode, variance, quartiles, percentiles, IQR, skewness, kurtosis, frequency tables, grouped aggregations, cross-tabulations, assumption-checked hypothesis tests (Shapiro-Wilk / D'Agostino, Welch's t-test, Mann-Whitney U, ANOVA, Kruskal-Wallis, Chi-square), Pearson/Spearman correlations, IQR/Z-score/Isolation Forest anomaly detection, time-series trends & seasonal decomposition, structured insights, and executive summaries.
5. **Interactive Visualization Engine:** Auto-recommendations and customizable Plotly JSON generation for bar, line, pie, donut, histogram, scatter, box, correlation heatmap, area, grouped bar, stacked bar, and bubble charts (with negative-value guards on pie/donut/bubble).
6. **ORION AI Assistant & Storytelling:** 11-step workflow using Groq API (or full local rule-based fallback when `GROQ_API_KEY` is unset): intent classification, structured JSON `QueryPlan`, strict Pydantic schema validation (never `eval`/`exec`/raw SQL), approved Pandas execution, Plotly chart generation, grounded explanation, conversation follow-ups, and multi-style (`business_executive`, `academic_researcher`, `student_friendly`, `technical_analyst`, `general_audience`) storytelling.
7. **Predictive Intelligence & Comparisons:** Leakage-free scikit-learn pipelines comparing Linear Regression / Random Forest / Gradient Boosting, Logistic Regression / Decision Tree / Random Forest, and chronological Linear Trend / Exponential Smoothing / ARIMA forecasting with 95% intervals, plus comparative analytics across datasets, time periods, categories, regions, and variables.
8. **ReportLab PDF Reports & Workspace History:** Editorial indigo-and-white downloadable PDF reports with embedded Matplotlib/Seaborn charts matching active dataset versions/filters, plus persistent workspace history (`/api/v1/history`).

---

## Windows & Python 3.12 Setup Instructions

### 1. Navigate to the backend directory
```powershell
cd backend
```

### 2. Create and activate a Python 3.12 virtual environment (recommended)
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(If `py -3.12` is not on PATH, invoke your Python 3.12 executable directly, e.g., `C:\Users\<User>\AppData\Local\Programs\Python\Python312\python.exe -m venv .venv`.)*

### 3. Install dependencies
```powershell
python -m pip install -r requirements.txt
```

### 4. Configure environment variables
Copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```

Generate a cryptographically strong `JWT_SECRET_KEY`:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(64))"
```
Paste the generated string into `.env`:
```env
JWT_SECRET_KEY=<your-generated-64-byte-secret>
GROQ_API_KEY=<optional-groq-api-key>
GROQ_MODEL=llama-3.3-70b-versatile
```
> **Note:** All statistical, cleaning, visualization, ML, forecasting, comparative, storytelling, PDF reporting, and local-fallback assistant features run cleanly even without a `GROQ_API_KEY`. In `development` mode, if `JWT_SECRET_KEY` is left empty, ORION generates an ephemeral runtime key per process; in `production`, `JWT_SECRET_KEY` is strictly required.

### 5. Run the API server
```powershell
python -m uvicorn app.main:app --reload --port 8000
```

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **Health Check:** http://localhost:8000/api/v1/health

---

## Sample Datasets

Five clearly labeled synthetic datasets live in `backend/samples/` (with intentional missing values, duplicates, case inconsistencies, and outliers):
- `synthetic_retail_sales.csv`
- `synthetic_student_performance.csv`
- `synthetic_employee_analytics.csv`
- `synthetic_healthcare_statistics.csv`
- `synthetic_ecommerce_transactions.csv`

Regenerate anytime via:
```powershell
python samples/generate_samples.py
```

---

## Running Automated Tests

```powershell
cd backend
python -m pytest -v
```

---

## Documentation

- [Database Schema & ER Diagram](docs/DATABASE_SCHEMA.md)
- [Frontend Integration Guide](docs/FRONTEND_INTEGRATION.md)

---

## Known Limitations

- **Live Groq Verification:** External Groq API calls require a valid `GROQ_API_KEY`; automated CI tests validate Groq integration via mocked API responses and verify the deterministic local fallback directly.
- **Forecasting Granularity:** Automated time-series forecasting aggregates observations to monthly, weekly, or daily intervals depending on date span and requires at least 6 aggregated periods (10+ training periods for ARIMA).
- **In-Memory Rate Limiting & Background Jobs:** The built-in sliding-window rate limiter and thread-pooled `JobManager` run in-process; multi-worker horizontal scaling in production should pair with Redis-backed rate limiting / Celery or ARQ task queues and PostgreSQL (`DATABASE_URL`).
- **Statistical Causality:** Correlation matrices, feature importances, and hypothesis tests quantify empirical association within the uploaded sample and do not establish causal relationships.
