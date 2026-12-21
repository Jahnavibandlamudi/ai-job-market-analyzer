from app.main import (
    GapRequest, Job, RecommendRequest, SalaryRequest, cluster_jobs, extract_skills,
    health, jobs, overview, overview_data, recommend_jobs, skill_gap,
)

def test_health_and_seeded_dashboard():
    assert health()['status'] == 'ok'
    data = overview()
    assert data['total_jobs'] >= 12
    assert data['synthetic_only'] is True
    assert data['top_skills']

def test_imported_rows_exclude_synthetic_rows_from_market_metrics():
    sample = Job(title='Sample Analyst', company='Example', location='Remote', description='', skills='["excel"]', experience='Entry', employment_type='Full-time', industry='Analytics', synthetic=True)
    imported = Job(title='Research Analyst', company='Real Org', location='Pune', description='', skills='["python","sql"]', experience='Mid', employment_type='Full-time', industry='Analytics', synthetic=False)
    data = overview_data([sample, imported])
    assert data['total_jobs'] == 1
    assert data['imported_jobs'] == 1
    assert data['synthetic_jobs'] == 1
    assert [x['skill'] for x in data['top_skills']] == ['python', 'sql']

def test_skill_extraction_normalizes_aliases():
    assert set(extract_skills('Python, React.js and AWS experience')) == {'python','react','aws'}

def test_job_filters_and_pagination():
    response = jobs(page=1, page_size=2)
    assert len(response['items']) == 2
    assert response['total'] >= 12

def test_skill_gap_uses_role_listing_data():
    response = skill_gap(GapRequest(role='Data Analyst', skills=['sql']))
    assert response['match_percentage'] > 0
    assert response['missing_skills']

def test_recommendations_return_explanations():
    response = recommend_jobs(RecommendRequest(skills=['python','sql'], preferred_role='Data Analyst', limit=3))
    assert len(response) == 3
    assert 'match_score' in response[0]

def test_clustering_groups_sample_jobs():
    response = cluster_jobs(clusters=3)
    assert len(response['clusters']) == 3

def test_salary_prediction_trains_from_sample_listings():
    from app.main import predict_salary
    result = predict_salary(SalaryRequest(role='Data Analyst', experience='Mid', skills=['sql']))
    assert result['predicted_salary'] > 0
    assert result['training_rows'] >= 5
    assert result['model'] == 'Random Forest Regressor'
