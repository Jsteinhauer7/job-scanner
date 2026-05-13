from flask import Flask, render_template, redirect, url_for, request
from flask_sqlalchemy import SQLAlchemy
from datetime import date
import os
import re
import requests

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(os.path.dirname(os.path.abspath(__file__)), 'jobs_market.db')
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
    try:
        resp = requests.get('https://remotive.com/api/remote-jobs?category=software-dev&limit=100', timeout=15)
        resp.raise_for_status()
        jobs = resp.json().get('jobs', [])
    except Exception as e:
        return 0, str(e)

    count = 0
    for job in jobs:
        if JobPosting.query.filter_by(remote_id=job['id']).first():
            continue
        text = strip_html(job.get('description', '')) + ' ' + job.get('title', '')
        found = [s for s in SKILLS if re.search(r'\b' + re.escape(s) + r'\b', text, re.IGNORECASE)]
        salary_text = job.get('salary', '')
        sal_min, sal_max = parse_salary(salary_text)
        db.session.add(JobPosting(
            remote_id=job['id'],
            title=job.get('title', ''),
            company=job.get('company_name', ''),
            url=job.get('url', ''),
            salary_text=salary_text,
            salary_min=sal_min,
            salary_max=sal_max,
            skills=','.join(found),
            date_posted=job.get('publication_date', '')[:10],
            date_scanned=date.today()
        ))
        count += 1
    db.session.commit()
    return count, None

@app.route('/')
def index():
    jobs = JobPosting.query.order_by(JobPosting.date_scanned.desc()).all()
    total = len(jobs)

    # Skill counts
    skill_counts = {}
    for job in jobs:
        for skill in job.skills.split(','):
            skill = skill.strip()
            if skill:
                skill_counts[skill] = skill_counts.get(skill, 0) + 1
    top_skills = sorted(skill_counts.items(), key=lambda x: x[1], reverse=True)[:15]

    # Salary stats
    salaries = [j.salary_min for j in jobs if j.salary_min]
    avg_salary = int(sum(salaries) / len(salaries)) if salaries else None
    salary_count = len(salaries)

    search = request.args.get('search', '').lower()
    if search:
        jobs = [j for j in jobs if search in j.title.lower() or search in j.company.lower() or search in j.skills.lower()]

    return render_template('index.html',
        jobs=jobs, total=total,
        top_skills=top_skills,
        avg_salary=avg_salary,
        salary_count=salary_count,
        search=request.args.get('search', '')
    )

@app.route('/scan', methods=['POST'])
def scan():
    scan_jobs()
    return redirect(url_for('index'))

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)
