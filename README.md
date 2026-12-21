# AI Job Market Analyzer
# Workscope

**A wider view of the job market.**

Workscope is a job market intelligence project I built using machine learning, data analytics, and full stack development.

The idea behind this project is to help students and job seekers understand which skills are in demand, explore job roles, estimate salaries, and identify skills they can learn for their target career.

## About the Project

I wanted to build a project that combines machine learning with a working web application.

Workscope takes job listing data and turns it into interactive insights through a dashboard. Users can explore listings, compare skills, get salary estimates, and find job recommendations based on their preferences.

## Features

- **Market Dashboard** — View job counts, popular skills, salary ranges, role distribution, and location insights.
- **Job Explorer** — Search listings and filter them by location, experience, and skills.
- **Skill Intelligence** — Explore frequently requested skills and skill combinations.
- **Salary Predictor** — Estimate annual salaries using a trained Random Forest model.
- **Skill Gap Analyzer** — Compare your skills with the requirements of a target role.
- **Job Recommendations** — Find relevant listings based on your skills and preferences.
- **Model Performance** — View model evaluation metrics.
- **Dataset Manager** — Import CSV files and view import history.

## Tech Stack

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- Recharts
- Framer Motion
- Lucide React

### Backend

- Python
- FastAPI
- SQLAlchemy
- Pydantic
- SQLite

### Machine Learning

- Pandas
- NumPy
- Scikit-learn
- TF-IDF
- Random Forest
- K-Means
- Cosine Similarity

## Machine Learning Features

### Salary Prediction

I used a Random Forest Regressor to estimate salaries from job titles, skills, locations, and experience levels.

The model is evaluated using MAE, RMSE, and R² when enough salary data is available.

### Job Clustering

K-Means groups similar job listings using text features generated with TF-IDF.

### Job Recommendations

TF-IDF and cosine similarity help rank job listings according to the user's skills and preferred role.

### Skill Gap Analysis

The application compares a user's current skills with skills found in listings for a selected role.

It also prioritizes missing skills based on their frequency in the dataset.

## Project Structure

```text
Workscope/
├── backend/
│   ├── app/
│   │   └── main.py
│   ├── tests/
│   ├── requirements.txt
│   └── run.py
├── src/
│   ├── App.tsx
│   ├── main.tsx
│   ├── api.ts
│   ├── types.ts
│   └── style.css
├── scripts/
│   └── build-local.mjs
├── .vscode/
├── package.json
├── setup.ps1
├── start.ps1
└── README.md
```

## Getting Started

### Requirements

Make sure you have the following installed.

- Python 3.10 or newer
- Node.js 20 or newer
- VS Code

### 1. Open the project

Open the Workscope folder in VS Code.

### 2. Install dependencies

Open the PowerShell terminal in VS Code and run

```powershell
.\setup.ps1
```

This creates the Python environment and installs the required packages.

### 3. Start the application

After setup finishes, run

```powershell
.\start.ps1
```

The frontend and backend will start in separate terminals.

### 4. Open Workscope

Open this address in your browser

http://127.0.0.1:5173/

The FastAPI documentation is available at

http://127.0.0.1:8000/docs

## Dataset

The project includes a small synthetic dataset so the application can be explored immediately.

The sample records are for demonstration purposes and do not represent actual job market statistics.

You can upload your own CSV file through the Dataset Manager.

Supported columns include

- `job_title`
- `company`
- `location`
- `description`
- `skills`
- `salary`
- `experience_level`
- `employment_type`
- `posted_date`

A job title column is required.

Salary values should be converted to annual INR before importing.

Once real listings are imported, the analysis uses those records and excludes the synthetic examples.

## API Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/health` | GET | Check backend status |
| `/api/dashboard/overview` | GET | Dashboard statistics |
| `/api/jobs` | GET | Explore job listings |
| `/api/jobs/import` | POST | Import a CSV file |
| `/api/ml/predict-salary` | POST | Estimate salary |
| `/api/ml/skill-gap` | POST | Analyze missing skills |
| `/api/ml/recommend-jobs` | POST | Recommend job listings |
| `/api/ml/cluster-jobs` | POST | Group similar jobs |
| `/api/models/performance` | GET | View model metrics |

## Running Tests

For backend tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
```

For frontend checks, run these from the project folder

```powershell
npm run lint
npm run build
```

## What I Learned

While building this project, I learned more about

- Connecting React to a FastAPI backend
- Working with SQLite using SQLAlchemy
- Cleaning and processing job listing data
- Applying machine learning to real application features
- Using TF-IDF for text analysis
- Building interactive charts with Recharts
- Structuring a full stack project

## Current Limitations

- The included dataset is synthetic.
- Salary estimates depend on the quality and size of the imported dataset.
- The skill dictionary covers a limited set of terms.
- CSV columns are mapped automatically.
- The application currently runs locally.

## Future Improvements

- Add more public job datasets
- Support multiple currencies
- Improve salary prediction with more training data
- Add resume upload and skill extraction
- Add user accounts and saved career profiles
- Deploy the frontend and backend online

## Project Status

Workscope is a working local portfolio project that I plan to continue improving.

## Author

Built by a student interested in machine learning, data science, and full stack development.
## Checks

Backend tests: `cd backend; pytest`. Frontend production build: `npm run build`. Lint: `npm run lint`.

