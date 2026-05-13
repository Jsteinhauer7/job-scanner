# Job Market Scanner

A data-driven web app that fetches 100+ real tech job postings, extracts in-demand skills and salary data, and displays everything in an interactive dashboard.

## Features

- **Live job scanning** — pulls real remote tech jobs from the Remotive API
- **Skill extraction** — scans each job description for 40+ tracked technologies
- **Salary parsing** — extracts salary ranges from job listings using regex
- **Interactive chart** — horizontal bar chart of the top 15 most in-demand skills
- **Skill rankings** — visual ranking list with proportional bars
- **Searchable job table** — filter by company, title, or skill
- **Duplicate prevention** — rescanning only adds new jobs, never duplicates

## Tech Stack

- Python 3 / Flask
- SQLite via Flask-SQLAlchemy
- Remotive API (free, no key required)
- Chart.js for data visualization
- Bootstrap 5 for layout

## Getting Started

### 1. Install dependencies

```bash
pip install flask flask-sqlalchemy requests
```

### 2. Run the app

```bash
python app.py
```

### 3. Open in browser

```
http://127.0.0.1:5000
```

Click **Scan Jobs Now** to fetch live job data. The first scan pulls 100+ postings and takes about 5–10 seconds.

## How It Works

1. Hits the Remotive API for remote software jobs
2. Strips HTML from job descriptions
3. Matches descriptions against a list of 40+ skills using regex
4. Extracts salary ranges with pattern matching
5. Stores everything in SQLite, skipping any duplicates
6. Renders stats, a skill frequency chart, and a searchable job table

## Project Structure

```
Job_Scanner/
├── app.py               # Flask app, scanner logic, database models
└── templates/
    ├── base.html        # Layout, nav, shared styles
    └── index.html       # Dashboard with chart and job table
```
