# Job Market Scanner

A data-driven web app that fetches 100+ real tech job postings, extracts in-demand skills and salary data, and displays everything in an interactive dashboard. API responses are validated with Pydantic before any data is processed or stored.

## Features

- **Live job scanning** — pulls real remote tech jobs from the Remotive API
- **Pydantic validation** — every API response is validated against a strict schema before processing; malformed or incomplete jobs are skipped gracefully
- **Skill extraction** — scans each job description for 40+ tracked technologies using regex
- **Salary parsing** — extracts salary ranges from job listings using pattern matching
- **Interactive chart** — horizontal bar chart of the top 15 most in-demand skills
- **Skill rankings** — visual ranking list with proportional bars
- **Searchable job table** — filter by company, title, or skill
- **Duplicate prevention** — rescanning only adds new jobs, never duplicates
- **Scan result feedback** — after each scan, a banner shows how many jobs were added and how many were skipped

## Tech Stack

- Python 3 / Flask
- SQLite via Flask-SQLAlchemy
- Pydantic for API response validation
- Remotive API (free, no key required)
- Chart.js for data visualization
- Bootstrap 5 for layout

## Getting Started

### 1. Install dependencies

```bash
pip install flask flask-sqlalchemy requests pydantic
```

### 2. Run the app

```bash
python app.py
```

Or double-click `run.bat` on Windows.

### 3. Open in browser

```
http://127.0.0.1:5000
```

Click **Scan Jobs Now** to fetch live job data. The first scan pulls 100+ postings and takes about 5–10 seconds.

## How It Works

1. Hits the Remotive API for remote software jobs
2. Validates the full API response shape using a `RemotiveResponse` Pydantic model
3. Validates each individual job using a `RemotiveJob` Pydantic model — skips any with missing or empty required fields
4. Strips HTML from job descriptions
5. Matches descriptions against a list of 40+ skills using regex
6. Extracts salary ranges with pattern matching
7. Stores everything in SQLite, skipping any duplicates
8. Renders stats, a skill frequency chart, and a searchable job table

## Validation Logic

Two Pydantic models handle data integrity:

- **`RemotiveJob`** — requires `id`, `url`, `title`, and `company_name`; enforces that title and company are non-empty; safely defaults optional fields (`description`, `salary`, `publication_date`) to empty strings instead of `None`
- **`RemotiveResponse`** — validates the top-level API response contains a `jobs` list in the expected shape

Any job that fails validation is skipped without crashing the scan. If the entire API response is malformed, the error is caught and surfaced in the UI.

## Project Structure

```
Job_Scanner/
├── app.py               # Flask app, Pydantic models, scanner logic, database models
├── run.bat              # Windows double-click launcher
└── templates/
    ├── base.html        # Layout, nav, shared styles
    └── index.html       # Dashboard with chart, job table, and scan result banner
```
