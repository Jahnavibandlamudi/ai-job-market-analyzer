# AI Job Market Analyzer

**A wider view of the job market.** Workscope is a local job market intelligence app that turns job listing data into skill demand, role, salary, and career fit insights.

## What it does

- Calculates listing, role, skill, experience, salary, and location summaries from the SQLite dataset.
- Imports CSV listings with flexible column names, duplicate checks, basic cleaning, skill extraction, and import history.
- Ranks in-demand skills and frequent skill pairs.
- Estimates salary with a scikit-learn Random Forest when at least five salary-labeled listings exist. Holdout MAE, RMSE, and R² appear with at least eight listings.
- Groups listings using TF-IDF and K-Means.
- Compares a user's skills with a selected role using frequency-weighted demand.
- Recommends listings using TF-IDF and cosine similarity.
- Provides a responsive React dashboard, explorer, analysis tools, and dataset manager.

## Stack

React, TypeScript, Vite, Tailwind CSS, Recharts, Framer Motion, Lucide; FastAPI, Pydantic, SQLAlchemy, SQLite, pandas, NumPy, and scikit-learn. The database URL can be changed to a PostgreSQL SQLAlchemy URL for a hosted setup.

## Dataset

No third-party dataset is bundled. On first run, Workscope creates a small **synthetic sample dataset** so the app can be explored immediately. Sample rows are visibly marked as synthetic and must not be interpreted as real labor-market statistics. Upload your own CSV from Dataset Manager to add listings. Sample rows are excluded from charts and ML analysis as soon as imported rows are present; if no imports exist, sample rows are used only to demonstrate the features. No external data source is claimed or attributed.

The CSV importer recognizes common names such as `title`, `job_title`, `position`, or `role`; `company` or `employer`; `location` or `city`; `description` or `job_description`; `skills` or `required_skills`; `salary`, `salary_min`, and `salary_max`; `experience_level`; `employment_type`; `posted_date`; and `industry`. A title column is required. Skills are read from a supplied skills column or extracted from descriptions with a small editable vocabulary. Numeric salary values are treated as annual INR; values marked LPA/lakh are scaled to INR. Convert other currencies and units to annual INR before import.

## Project layout

```text
backend/app/main.py    FastAPI routes, SQLAlchemy models, data pipeline, and ML services
backend/run.py         Local API entry point
src/                   React application, API client, and styles
backend/insightly.db   Created automatically on first backend run
```

## Run locally

Requirements: Python 3.10+ and Node.js 20+.

1. Open this folder in VS Code.
2. In a PowerShell terminal, run the one-time setup:

   ```powershell
   .\setup.ps1
   ```

3. Start Workscope by running `.\start.ps1`, or open **Terminal → Run Task → Start Workscope** in VS Code. The script opens the API in a separate PowerShell window and runs Vite in the VS Code terminal.

   Open the local Vite address (normally <http://127.0.0.1:5173>). The API and interactive docs are at <http://127.0.0.1:8000> and <http://127.0.0.1:8000/docs>.

On Windows, `start.ps1` opens both processes in separate PowerShell windows after dependencies are installed. To set another API origin, copy `.env.example` to `.env` and set `VITE_API_URL`; Vite loads frontend environment variables at startup.

## API overview

- `GET /api/dashboard/overview`, `/skill-demand`, `/role-distribution`, `/salary-insights`, `/experience-distribution`
- `GET /api/jobs`, `/api/jobs/{id}`, `/api/jobs/filters`; `POST /api/jobs/import`
- `POST /api/ml/predict-salary`, `/cluster-jobs`, `/skill-gap`, `/recommend-jobs`
- `GET /api/analytics/top-skills`, `/skills-by-role`, `/salary-by-role`, `/location-insights`
- `GET /api/models/performance`; `POST /api/models/retrain`
- `GET /api/datasets/stats`, `/datasets/imports`

The API docs show request shapes and query filters. Job results are paginated by `page` and `page_size`.

## Model notes and limitations

Salary training uses title, location, experience, employment type, and skills as TF-IDF features, with a Random Forest regressor. A random holdout is used when there are at least eight labeled rows; smaller datasets still train for estimates at five rows, but no fabricated evaluation metrics are reported. Estimates reflect only the provided records and are not guaranteed compensation.

Clustering uses TF-IDF text features and configurable K-Means; it reports representative titles and frequent skills, not an accuracy score. Recommendations use TF-IDF cosine similarity. Skill extraction uses a maintainable dictionary rather than a large language model. Results are limited by dataset coverage, text quality, currency consistency, and the vocabulary. The SQLite database is local and the first importer stores rows in one transaction. Authentication, enterprise access control, provenance verification, and background model workers are outside this local portfolio build.

## Deployment

For a Python host such as Render, install `backend/requirements.txt`, run `uvicorn app.main:app --host 0.0.0.0 --port $PORT` with `backend` as the working directory, and configure `DATABASE_URL` and `CORS_ORIGINS`. Use a persistent PostgreSQL database for hosted data. For Vercel, build from the repository root with `npm run build` and publish `dist`; set `VITE_API_URL` to the deployed API's `/api` URL. The API's `CORS_ORIGINS` must include the deployed frontend origin. No deployment is configured or claimed here.

## Checks

Backend tests: `cd backend; pytest`. Frontend production build: `npm run build`. Lint: `npm run lint`.

