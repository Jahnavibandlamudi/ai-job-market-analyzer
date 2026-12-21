from __future__ import annotations

import csv
import io
import json
import os
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from statistics import mean, median
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, Float, Integer, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR.parent / ".env")
DB_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'insightly.db'}")
engine = create_engine(DB_URL, connect_args={"check_same_thread": False} if DB_URL.startswith("sqlite") else {})

class Base(DeclarativeBase):
    pass

class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(240), index=True)
    company: Mapped[str] = mapped_column(String(240), default="Undisclosed")
    location: Mapped[str] = mapped_column(String(240), default="Not specified")
    description: Mapped[str] = mapped_column(Text, default="")
    skills: Mapped[str] = mapped_column(Text, default="[]")
    salary_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    salary_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    experience: Mapped[str] = mapped_column(String(80), default="Not specified")
    employment_type: Mapped[str] = mapped_column(String(80), default="Full-time")
    posted_date: Mapped[str | None] = mapped_column(String(40), nullable=True)
    industry: Mapped[str] = mapped_column(String(120), default="Technology")
    synthetic: Mapped[bool] = mapped_column(Boolean, default=False)

class ImportRecord(Base):
    __tablename__ = "imports"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column(String(240))
    imported_at: Mapped[str] = mapped_column(String(40))
    rows_seen: Mapped[int] = mapped_column(Integer)
    rows_added: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(40))

Base.metadata.create_all(engine)

SKILL_TERMS = {
    "python": ["python"], "sql": ["sql", "postgresql", "mysql"], "javascript": ["javascript"],
    "typescript": ["typescript"], "react": ["react", "react.js"], "fastapi": ["fastapi"], "aws": ["aws", "amazon web services"],
    "docker": ["docker"], "kubernetes": ["kubernetes", "k8s"], "machine learning": ["machine learning", "ml"],
    "pandas": ["pandas"], "scikit-learn": ["scikit-learn", "sklearn"], "communication": ["communication"],
    "excel": ["excel"], "tableau": ["tableau"], "power bi": ["power bi"], "statistics": ["statistics"],
    "git": ["git"], "linux": ["linux"], "java": ["java"], "c++": ["c++"], "node.js": ["node.js", "nodejs"],
    "html": ["html"], "css": ["css"], "azure": ["azure"], "gcp": ["gcp", "google cloud"],
    "tensorflow": ["tensorflow"], "pytorch": ["pytorch"], "nlp": ["nlp", "natural language processing"],
    "airflow": ["airflow"], "spark": ["apache spark", "spark"], "figma": ["figma"], "project management": ["project management"],
}

SAMPLE = [
 ("Data Analyst", "Northstar Labs", "Bengaluru, India", "Analyze product data, build dashboards, communicate insights with SQL, Python, Excel, Tableau and statistics.", "SQL|Python|Excel|Tableau|Statistics", 900000, 1500000, "Mid", "Full-time", "Analytics"),
 ("Machine Learning Engineer", "Orbit AI", "Remote", "Build machine learning services with Python, pandas, scikit-learn, Docker, AWS and SQL.", "Python|Machine Learning|Pandas|Scikit-learn|Docker|AWS|SQL", 1800000, 3200000, "Senior", "Full-time", "AI"),
 ("Frontend Engineer", "Lumen Studio", "Mumbai, India", "Create accessible web interfaces with React, TypeScript, JavaScript, CSS, HTML and Git.", "React|TypeScript|JavaScript|CSS|HTML|Git", 1200000, 2200000, "Mid", "Full-time", "Software"),
 ("Backend Developer", "Cloudline", "Hyderabad, India", "Design APIs and services using Python, FastAPI, PostgreSQL, Docker, AWS and Linux.", "Python|FastAPI|SQL|Docker|AWS|Linux", 1400000, 2600000, "Mid", "Full-time", "Software"),
 ("Data Scientist", "Brightfield", "Remote", "Develop predictive models using Python, SQL, statistics, machine learning, pandas and scikit-learn.", "Python|SQL|Statistics|Machine Learning|Pandas|Scikit-learn", 1600000, 2800000, "Senior", "Full-time", "AI"),
 ("Business Analyst", "Cedar Finance", "Delhi, India", "Partner with teams, analyze business metrics and create reports using Excel, SQL, Power BI and communication.", "Excel|SQL|Power BI|Communication", 800000, 1400000, "Entry", "Full-time", "Finance"),
 ("Cloud Engineer", "Skyward Systems", "Pune, India", "Automate cloud infrastructure with AWS, Kubernetes, Docker, Linux, Python and Terraform.", "AWS|Kubernetes|Docker|Linux|Python", 1500000, 2700000, "Senior", "Full-time", "Cloud"),
 ("Product Designer", "Mosaic", "Bengaluru, India", "Lead product design, prototypes and collaborative delivery with Figma, communication and project management.", "Figma|Communication|Project Management", 1000000, 1800000, "Mid", "Full-time", "Design"),
 ("Data Engineer", "River Analytics", "Chennai, India", "Build reliable data pipelines with Python, SQL, Spark, Airflow, AWS and Docker.", "Python|SQL|Spark|Airflow|AWS|Docker", 1500000, 2700000, "Mid", "Full-time", "Analytics"),
 ("NLP Engineer", "Lexicon AI", "Remote", "Train language models and deploy NLP applications using Python, PyTorch, NLP, AWS and machine learning.", "Python|PyTorch|NLP|AWS|Machine Learning", 1900000, 3400000, "Senior", "Full-time", "AI"),
 ("Java Developer", "Granite Tech", "Hyderabad, India", "Build backend systems in Java with SQL, Docker, Kubernetes, Linux and Git.", "Java|SQL|Docker|Kubernetes|Linux|Git", 1100000, 2100000, "Mid", "Full-time", "Software"),
 ("Junior Data Analyst", "Fieldnote", "Remote", "Support reporting and analysis using SQL, Excel, Python, Tableau and communication.", "SQL|Excel|Python|Tableau|Communication", 600000, 1000000, "Entry", "Full-time", "Analytics"),
]

def clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()

def extract_skills(text: str) -> list[str]:
    haystack = f" {clean_text(text).lower()} "
    found = []
    for canonical, variants in SKILL_TERMS.items():
        if any(re.search(r"(?<![\w+#])" + re.escape(v) + r"(?![\w+#])", haystack) for v in variants):
            found.append(canonical)
    return found

def job_dict(j: Job) -> dict[str, Any]:
    return {"id":j.id,"title":j.title,"company":j.company,"location":j.location,"description":j.description,
            "skills":json.loads(j.skills or "[]"),"salary_min":j.salary_min,"salary_max":j.salary_max,
            "experience":j.experience,"employment_type":j.employment_type,"posted_date":j.posted_date,
            "industry":j.industry,"synthetic":j.synthetic}

def all_jobs(db: Session) -> list[Job]:
    return list(db.scalars(select(Job).order_by(Job.id.desc())))

def analysis_jobs(jobs: list[Job]) -> list[Job]:
    imported = [job for job in jobs if not job.synthetic]
    return imported or jobs

def seed():
    with Session(engine) as db:
        if db.scalar(select(Job.id).limit(1)) is None:
            for row in SAMPLE:
                title,company,location,description,skills,smin,smax,exp,etype,industry=row
                db.add(Job(title=title,company=company,location=location,description=description,skills=json.dumps([x.strip().lower() for x in skills.split("|")]),salary_min=smin,salary_max=smax,experience=exp,employment_type=etype,industry=industry,synthetic=True,posted_date="2026-12-01"))
            db.commit()
seed()

app = FastAPI(title="Workscope API", description="Job market analytics, ML insights, and dataset import.", version="1.0.0")
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in origins], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class SalaryRequest(BaseModel):
    role: str
    experience: str = "Mid"
    location: str = ""
    skills: list[str] = Field(default_factory=list)
    employment_type: str = "Full-time"

class GapRequest(BaseModel):
    role: str
    skills: list[str] = Field(default_factory=list)

class RecommendRequest(BaseModel):
    skills: list[str] = Field(default_factory=list)
    preferred_role: str = ""
    experience: str = ""
    limit: int = Field(default=5, ge=1, le=20)

def overview_data(jobs: list[Job]):
    rows=analysis_jobs(jobs)
    counts=Counter(s for j in rows for s in json.loads(j.skills or "[]"))
    role_counts=Counter(j.title for j in rows)
    salaries=[(j.salary_min+j.salary_max)/2 for j in rows if j.salary_min is not None and j.salary_max is not None]
    return {"total_jobs":len(rows),"unique_roles":len(role_counts),"unique_skills":len(counts),"average_salary":round(mean(salaries),0) if salaries else None,
            "salary_currency":"INR (numeric values assumed annual)","synthetic_only":bool(rows) and all(j.synthetic for j in rows),"synthetic_jobs":sum(j.synthetic for j in jobs),"imported_jobs":sum(not j.synthetic for j in jobs),"includes_synthetic":any(j.synthetic for j in jobs),"last_updated":datetime.now(timezone.utc).isoformat(),
            "top_skills":[{"skill":k,"count":v} for k,v in counts.most_common(10)],"role_distribution":[{"role":k,"count":v} for k,v in role_counts.most_common(8)],
            "experience_distribution":[{"level":k,"count":v} for k,v in Counter(j.experience for j in rows).most_common()],
            "location_distribution":[{"location":k,"count":v} for k,v in Counter(j.location for j in rows).most_common(8)]}

@app.get("/api/health")
def health(): return {"status":"ok","service":"Workscope API"}

@app.get("/api/dashboard/overview")
def overview():
    with Session(engine) as db: return overview_data(all_jobs(db))

@app.get("/api/dashboard/skill-demand")
@app.get("/api/analytics/top-skills")
def skill_demand(limit:int=Query(20,ge=1,le=100),role:str=""):
    with Session(engine) as db:
        jobs=analysis_jobs(all_jobs(db))
        if role: jobs=[j for j in jobs if role.lower() in j.title.lower()]
        cnt=Counter(s for j in jobs for s in json.loads(j.skills or "[]"))
        return [{"skill":k,"count":v} for k,v in cnt.most_common(limit)]

@app.get("/api/dashboard/role-distribution")
def roles():
    with Session(engine) as db: return overview_data(all_jobs(db))["role_distribution"]

@app.get("/api/dashboard/experience-distribution")
def experience_dist():
    with Session(engine) as db: return overview_data(all_jobs(db))["experience_distribution"]

@app.get("/api/dashboard/salary-insights")
@app.get("/api/analytics/salary-by-role")
def salary_insights():
    with Session(engine) as db:
        groups=defaultdict(list)
        for j in analysis_jobs(all_jobs(db)):
            if j.salary_min is not None and j.salary_max is not None: groups[j.title].append((j.salary_min,j.salary_max))
        return [{"role":k,"min_salary":round(mean(x[0] for x in v),0),"max_salary":round(mean(x[1] for x in v),0),"listings":len(v)} for k,v in groups.items()]

@app.get("/api/analytics/skills-by-role")
def skills_by_role(role:str=""):
    with Session(engine) as db:
        result=[]
        for j in analysis_jobs(all_jobs(db)):
            if not role or role.lower() in j.title.lower(): result.append({"role":j.title,"skills":json.loads(j.skills or "[]")})
        return result

@app.get("/api/analytics/location-insights")
def location_insights():
    with Session(engine) as db: return overview_data(all_jobs(db))["location_distribution"]

@app.get("/api/jobs")
def jobs(search:str="",location:str="",experience:str="",employment_type:str="",skill:str="",sort_by:str="",page:int=Query(1,ge=1),page_size:int=Query(12,ge=1,le=100)):
    with Session(engine) as db:
        rows=all_jobs(db)
        rows=[j for j in rows if (not search or search.lower() in j.title.lower() or search.lower() in j.description.lower()) and (not location or location.lower() in j.location.lower()) and (not experience or experience.lower()==j.experience.lower()) and (not employment_type or employment_type.lower()==j.employment_type.lower()) and (not skill or skill.lower() in j.skills.lower())]
        if sort_by=="salary": rows.sort(key=lambda x:x.salary_max or 0,reverse=True)
        elif sort_by=="title": rows.sort(key=lambda x:x.title.lower())
        total=len(rows); start=(page-1)*page_size
        return {"items":[job_dict(j) for j in rows[start:start+page_size]],"total":total,"page":page,"page_size":page_size,"pages":(total+page_size-1)//page_size}

@app.get("/api/jobs/filters")
def job_filters():
    with Session(engine) as db:
        rows=all_jobs(db)
        return {"locations":sorted({j.location for j in rows}),"experience_levels":sorted({j.experience for j in rows}),"employment_types":sorted({j.employment_type for j in rows}),"skills":sorted({s for j in rows for s in json.loads(j.skills or "[]")}),"roles":sorted({j.title for j in rows})}

@app.get("/api/jobs/{job_id}")
def get_job(job_id:int):
    with Session(engine) as db:
        j=db.get(Job,job_id)
        if not j: raise HTTPException(404,"Job listing not found")
        return job_dict(j)

def normalize_key(k:str)->str:
    return re.sub(r"[^a-z0-9]","",k.lower())

def find_value(row:dict, aliases:list[str], default=""):
    normalized={normalize_key(str(k)):v for k,v in row.items()}
    for alias in aliases:
        if normalize_key(alias) in normalized: return normalized[normalize_key(alias)]
    return default

def parse_salary(value:Any):
    nums=re.findall(r"\d+(?:\.\d+)?",str(value or "").replace(",",""))
    if not nums:return (None,None)
    vals=[float(x) for x in nums[:2]]
    mult=100000 if re.search(r"(?i)\b(lpa|lakh|lakhs)\b",str(value)) else 1
    return vals[0]*mult, (vals[-1]*mult if len(vals)>1 else vals[0]*mult)

@app.post("/api/jobs/import")
async def import_jobs(file:UploadFile=File(...)):
    import pandas as pd
    filename=file.filename or "upload.csv"
    if not filename.lower().endswith(".csv"): raise HTTPException(415,"Please upload a CSV file")
    raw=await file.read()
    try:
        df=pd.read_csv(io.BytesIO(raw)).fillna("")
    except Exception as e: raise HTTPException(400,f"Could not read CSV: {e}")
    if df.empty: raise HTTPException(400,"The CSV has no job rows")
    rows=df.to_dict(orient="records")
    aliases={"title":["title","job_title","position","role"],"company":["company","company_name","employer"],"location":["location","city","job_location"],"description":["description","job_description","details"],"skills":["skills","required_skills"],"salary":["salary","salary_range","annual_salary"],"experience":["experience","experience_level","seniority"],"employment":["employment_type","job_type","type"],"date":["posted_date","date_posted","date"],"industry":["industry","category"]}
    if not any(find_value(rows[0],aliases["title"])): raise HTTPException(422,"A job title column is required (title, job_title, position, or role)")
    added=0; seen=set()
    with Session(engine) as db:
        for row in rows:
            title=clean_text(find_value(row,aliases["title"]))
            if not title: continue
            company=clean_text(find_value(row,aliases["company"],"Undisclosed")) or "Undisclosed"
            location=clean_text(find_value(row,aliases["location"],"Not specified")) or "Not specified"
            desc=clean_text(find_value(row,aliases["description"]))
            provided=find_value(row,aliases["skills"])
            skills=[s.strip().lower() for s in re.split(r"[,;|]",str(provided)) if s.strip()] or extract_skills(desc)
            smin,smax=parse_salary(find_value(row,aliases["salary"]))
            if not smin:
                lo=find_value(row,["salary_min","min_salary"]); hi=find_value(row,["salary_max","max_salary"])
                try:smin=float(lo) if lo else None;smax=float(hi) if hi else smin
                except ValueError: smin=smax=None
            key=(title.lower(),company.lower(),location.lower())
            if key in seen: continue
            seen.add(key)
            exists=db.scalar(select(Job.id).where(Job.title==title,Job.company==company,Job.location==location,Job.synthetic.is_(False)))
            if exists: continue
            db.add(Job(title=title,company=company,location=location,description=desc,skills=json.dumps(skills),salary_min=smin,salary_max=smax,experience=clean_text(find_value(row,aliases["experience"],"Not specified")) or "Not specified",employment_type=clean_text(find_value(row,aliases["employment"],"Full-time")) or "Full-time",posted_date=clean_text(find_value(row,aliases["date"])) or None,industry=clean_text(find_value(row,aliases["industry"],"Other")) or "Other",synthetic=False)); added+=1
        db.add(ImportRecord(filename=filename,imported_at=datetime.now(timezone.utc).isoformat(),rows_seen=len(rows),rows_added=added,status="completed"));db.commit()
        return {"filename":filename,"rows_seen":len(rows),"rows_added":added,"total_jobs":len(all_jobs(db)),"message":"CSV imported successfully"}

def salary_training(jobs:list[Job]):
    usable=[j for j in jobs if j.salary_min is not None and j.salary_max is not None]
    if len(usable)<5: return None
    import numpy as np
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
    from sklearn.model_selection import train_test_split
    texts=[f"{j.title} {j.experience} {j.location} {j.employment_type} {' '.join(json.loads(j.skills or '[]'))}" for j in usable]
    y=np.array([(j.salary_min+j.salary_max)/2 for j in usable])
    vec=TfidfVectorizer(ngram_range=(1,2),min_df=1)
    tx=vec.fit_transform(texts)
    model=RandomForestRegressor(n_estimators=100,random_state=42,min_samples_leaf=1)
    metrics={"model":"Random Forest Regressor","training_rows":len(usable),"mae":None,"rmse":None,"r2":None,"evaluation":"Trained on all available labeled rows; holdout metrics shown when at least 8 rows are available."}
    if len(usable)>=8:
        a,b=train_test_split(np.arange(len(y)),test_size=.25,random_state=42)
        m=RandomForestRegressor(n_estimators=100,random_state=42,min_samples_leaf=1).fit(tx[a],y[a]); pred=m.predict(tx[b])
        metrics.update(mae=round(float(mean_absolute_error(y[b],pred)),2),rmse=round(float(np.sqrt(mean_squared_error(y[b],pred))),2),r2=round(float(r2_score(y[b],pred)),3))
    model.fit(tx,y)
    return vec,model,metrics

@app.post("/api/ml/predict-salary")
def predict_salary(payload:SalaryRequest):
    with Session(engine) as db:
        jobs=analysis_jobs(all_jobs(db)); trained=salary_training(jobs)
        if not trained: raise HTTPException(422,"Salary prediction needs at least 5 listings with salary ranges. Import more salary-labeled rows to enable it.")
        vec,model,metrics=trained
        text=f"{payload.role} {payload.experience} {payload.location} {payload.employment_type} {' '.join(payload.skills)}"
        prediction=float(model.predict(vec.transform([text]))[0]); role_matches=[j for j in jobs if SequenceMatcher(None,payload.role.lower(),j.title.lower()).ratio()>.45 and j.salary_min is not None]
        range_lo=median(j.salary_min for j in role_matches) if role_matches else prediction*.82
        range_hi=median(j.salary_max for j in role_matches) if role_matches else prediction*1.18
        return {"predicted_salary":round(prediction),"currency":"INR (numeric values assumed annual)","range":{"min":round(min(range_lo,prediction)),"max":round(max(range_hi,prediction))},"model":metrics["model"],"metrics":metrics,"training_rows":metrics["training_rows"],"caveat":"Estimate derived from the imported dataset; not a guaranteed salary."}

@app.post("/api/ml/skill-gap")
def skill_gap(payload:GapRequest):
    with Session(engine) as db:
        matches=[j for j in analysis_jobs(all_jobs(db)) if payload.role.lower() in j.title.lower()]
        if not matches: raise HTTPException(404,"No listings match that role yet. Import more jobs or choose another role.")
        counts=Counter(s for j in matches for s in json.loads(j.skills or "[]")); required=[s for s,_ in counts.most_common()]
        have={s.lower().strip() for s in payload.skills}; matched=[s for s in required if s in have]; missing=[{"skill":s,"demand":counts[s]} for s in required if s not in have]
        total=sum(counts.values()); coverage=sum(counts[s] for s in matched)/total if total else 0
        return {"role":payload.role,"match_percentage":round(coverage*100),"matching_skills":matched,"missing_skills":missing,"learning_priority":missing,"listing_count":len(matches),"explanation":"Match is weighted by how often each skill appears in matching listings. Recommendations reflect this dataset only and do not guarantee employment."}

@app.post("/api/ml/recommend-jobs")
def recommend_jobs(payload:RecommendRequest):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    with Session(engine) as db:
        jobs=analysis_jobs(all_jobs(db))
        if not jobs:return []
        corpus=[f"{j.title} {j.description} {' '.join(json.loads(j.skills or '[]'))} {j.experience} {j.location}" for j in jobs]
        query=f"{payload.preferred_role} {' '.join(payload.skills)} {payload.experience}"
        vec=TfidfVectorizer(stop_words="english",ngram_range=(1,2)); matrix=vec.fit_transform(corpus+[query]); scores=cosine_similarity(matrix[-1],matrix[:-1]).ravel()
        out=[]
        for i in scores.argsort()[::-1][:payload.limit]:
            j=jobs[int(i)]; job=job_dict(j); js=set(job["skills"]); yours={s.lower().strip() for s in payload.skills}
            job.update(match_score=round(float(scores[i])*100),matched_skills=sorted(js&yours),missing_skills=sorted(js-yours));out.append(job)
        return out

@app.post("/api/ml/cluster-jobs")
def cluster_jobs(clusters:int=Query(4,ge=2,le=10)):
    from sklearn.cluster import KMeans
    from sklearn.feature_extraction.text import TfidfVectorizer
    with Session(engine) as db:
        jobs=analysis_jobs(all_jobs(db))
        if len(jobs)<2: raise HTTPException(422,"At least two job listings are needed for clustering")
        n=min(clusters,len(jobs)); corpus=[f"{j.title} {' '.join(json.loads(j.skills or '[]'))} {j.description} {j.experience}" for j in jobs]
        vec=TfidfVectorizer(stop_words="english",ngram_range=(1,2)); mat=vec.fit_transform(corpus)
        labels=KMeans(n_clusters=n,random_state=42,n_init=10).fit_predict(mat)
        result=[]
        for c in range(n):
            group=[jobs[i] for i,x in enumerate(labels) if x==c]; skill_counts=Counter(s for j in group for s in json.loads(j.skills or "[]"))
            titles=Counter(j.title for j in group)
            result.append({"cluster":c+1,"size":len(group),"name":titles.most_common(1)[0][0],"representative_roles":[x for x,_ in titles.most_common(3)],"top_skills":[{"skill":k,"count":v} for k,v in skill_counts.most_common(6)],"jobs":[job_dict(j) for j in group]})
        return {"algorithm":"TF-IDF + K-Means","clusters":result,"silhouette_score":None,"note":"Unsupervised grouping; no accuracy score is claimed."}

@app.get("/api/models/performance")
def model_performance():
    with Session(engine) as db:
        jobs=analysis_jobs(all_jobs(db)); train=salary_training(jobs)
        return {"salary":train[2] if train else {"model":"Random Forest Regressor","training_rows":0,"available":False,"message":"Import at least 5 listings with salary ranges."},"clustering":{"algorithm":"TF-IDF + K-Means","training_rows":len(jobs),"status":"ready" if len(jobs)>=2 else "needs more listings","evaluation":"Unsupervised; no accuracy score."},"recommendations":{"algorithm":"TF-IDF + cosine similarity","training_rows":len(jobs),"status":"ready" if jobs else "needs listings"}}

@app.post("/api/models/retrain")
def retrain(): return model_performance()

@app.get("/api/datasets/imports")
def imports():
    with Session(engine) as db:
        return [{"id":x.id,"filename":x.filename,"imported_at":x.imported_at,"rows_seen":x.rows_seen,"rows_added":x.rows_added,"status":x.status} for x in db.scalars(select(ImportRecord).order_by(ImportRecord.id.desc()))]

@app.get("/api/datasets/stats")
def dataset_stats():
    with Session(engine) as db:
        jobs=all_jobs(db); return {**overview_data(jobs),"sample_data_notice":"Sample rows are synthetic. Analytics use them only until real listings are imported; once imported, sample rows are excluded from analysis."}
