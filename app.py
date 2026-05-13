from flask import Flask, render_template, redirect, url_for, request
from flask_sqlalchemy import SQLAlchemy
from pydantic import BaseModel, field_validator, ValidationError
from typing import Optional
from datetime import date
import os
import re
import requests

app = Flask(__name__)
database_url = os.environ.get('DATABASE_URL', 'sqlite:///' + os.path.join(os.path.dirname(os.path.abspath(__file__)), 'jobs_market.db'))
if database_url.startswith('postgres://'):
    database_url = database_url.replace('postgres://', 'postgresql://', 1)
app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

SKILLS = [
    'Python', 'JavaScript', 'TypeScript', 'React', 'Node.js', 'Vue', 'Angular',
    'SQL', 'PostgreSQL', 'MySQL', 'MongoDB', 'Redis', 'GraphQL', 'REST API',
    'AWS', 'Azure', 'GCP', 'Docker', 'Kubernetes', 'Terraform', 'CI/CD', 'Linux',
    'Django', 'Flask', 'FastAPI', 'Rails', 'PHP', 'Java', 'Go', 'Rust', 'C++', 'C#',
    'Machine Learning', 'TensorFlow', 'PyTorch', 'Pandas', 'Spark', 'Kafka',
    'Elasticsearch', 'Git', 'Agile', 'Scrum'
]

# --- Pydantic models ---
# These define what a valid job from the API must look like.
# If a job is missing required fields or has wrong types, it gets skipped.

class RemotiveJob(BaseModel):
    id: int
    url: str
    title: str
    company_name: str
    description: Optional[str] = ''
    salary: Optional[str] = ''
    publication_date: Optional[str] = ''

    @field_validator('title', 'company_name')
    @classmethod
    def must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('must not be empty')
        return v.strip()

    @field_validator('description', 'salary', 'publication_date', mode='before')
    @classmethod
    def none_to_empty(cls, v):
        return v or ''

class RemotiveResponse(BaseModel):
    jobs: list[RemotiveJob]

# --- Database model ---

class JobPosting(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    remote_id = db.Column(db.Integer, unique=True)
    title = db.Column(db.String(200))
    company = db.Column(db.String(200))
    url = db.Column(db.String(500))
    salary_text = db.Column(db.String(200), default='')
    salary_min = db.Column(db.Integer, nullable=True)
    salary_max = db.Column(db.Integer, nullable=True)
    skills = db.Column(db.Text, default='')
    date_posted = db.Column(db.String(50))
    date_scanned = db.Column(db.Date)

def strip_html(html):
    return re.sub(r'<[^>]+>', ' ', html or '')

def parse_salary(text):
    if not text:
        return None, None
    clean = text.replace(',', '')
    matches = re.findall(r'\$?([\d]+(?:\.\d+)?)\s*([kK]?)', clean)
    values = []
    for num, suffix in matches:
        val = float(num)
        if suffix.lower() == 'k':
            val *= 1000
        if val >= 10000:
            values.append(int(val))
    if len(values) >= 2:
        return min(values), max(values)
    elif len(values) == 1:
        return values[0], None
    return None, None

def scan_jobs():
    # Fetch raw data from API
    try:
        resp = requests.get('https://remotive.com/api/remote-jobs?category=software-dev&limit=100', timeout=15)
        resp.raise_for_status()
        raw = resp.json()
    except Exception as e:
        return 0, 0, str(e)

    # Validate the full response shape
    try:
        validated = RemotiveResponse(**raw)
    except ValidationError as e:
        return 0, 0, f'API response format unexpected: {e}'

    count = 0
    skipped = 0

    for job in validated.jobs:
        # Skip if already in database
        if JobPosting.query.filter_by(remote_id=job.id).first():
            continue

        # Extract skills and salary from validated fields
        text = strip_html(job.description) + ' ' + job.title
        found = [s for s in SKILLS if re.search(r'\b' + re.escape(s) + r'\b', text, re.IGNORECASE)]
        sal_min, sal_max = parse_salary(job.salary)

        try:
            db.session.add(JobPosting(
                remote_id=job.id,
                title=job.title,
                company=job.company_name,
                url=job.url,
                salary_text=job.salary,
                salary_min=sal_min,
                salary_max=sal_max,
                skills=','.join(found),
                date_posted=job.publication_date[:10] if job.publication_date else '',
                date_scanned=date.today()
            ))
            count += 1
        except Exception:
            db.session.rollback()
            skipped += 1

    db.session.commit()
    return count, skipped, None

@app.route('/')
def index():
    jobs = JobPosting.query.order_by(JobPosting.date_scanned.desc()).all()
    total = len(jobs)

    skill_counts = {}
    for job in jobs:
        for skill in job.skills.split(','):
            skill = skill.strip()
            if skill:
                skill_counts[skill] = skill_counts.get(skill, 0) + 1
    top_skills = sorted(skill_counts.items(), key=lambda x: x[1], reverse=True)[:15]

    salaries = [j.salary_min for j in jobs if j.salary_min]
    avg_salary = int(sum(salaries) / len(salaries)) if salaries else None
    salary_count = len(salaries)

    search = request.args.get('search', '').lower()
    if search:
        jobs = [j for j in jobs if search in j.title.lower() or search in j.company.lower() or search in j.skills.lower()]

    scan_result = request.args.get('scan_result')

    return render_template('index.html',
        jobs=jobs, total=total,
        top_skills=top_skills,
        avg_salary=avg_salary,
        salary_count=salary_count,
        search=request.args.get('search', ''),
        scan_result=scan_result
    )

@app.route('/scan', methods=['POST'])
def scan():
    added, skipped, error = scan_jobs()
    if error:
        result = f'error:{error}'
    else:
        result = f'{added} new jobs added, {skipped} skipped'
    return redirect(url_for('index', scan_result=result))

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)
