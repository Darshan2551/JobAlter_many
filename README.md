# 🚀 AI Job Hunter System

A production-grade full-stack web application that helps **Darshan T** discover, track, and apply to jobs faster using AI-powered matching, real-time Telegram alerts, and a beautiful web dashboard.

> ✅ **Policy Compliant**: This system only collects publicly available job listings and sends you the official apply links. It **does NOT automate job applications**.

---

## 🌟 Features

| Feature | Description |
|---|---|
| 🔍 Job Sniper | Scans 7 platforms every 5 minutes |
| 🤖 AI Matching | Weighted scoring engine (50/20/15/15) |
| 📱 Telegram Alerts | Instant alerts for jobs >80% match |
| 📊 Dashboard | Real-time stats + 6-column Kanban pipeline |
| 📄 Resume Analyzer | Upload PDF, compare vs job descriptions |
| 📈 Analytics | Charts: timeline, platforms, score distribution |
| 📅 Daily Digest | Morning Telegram summary at 9 AM IST |

---

## ⚡ Quick Start (Recommended: Docker Compose)

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- Git

### 1. Clone & Configure

```bash
git clone <your-repo> JobFinder_many
cd JobFinder_many

# Copy and edit the config
cp .env.example .env
```

Edit `.env` with your Telegram credentials:
```ini
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
```

### 2. Start Everything

```bash
docker compose up -d
```

This starts:
- PostgreSQL database
- Redis (Celery broker)
- FastAPI backend at `http://localhost:8000`
- Celery worker (job scraper + matcher)
- Celery beat (cron scheduler)
- Telegram bot
- Flower monitor at `http://localhost:5555`
- Next.js dashboard at **`http://localhost:3000`**

### 3. Open the Dashboard

Visit → **http://localhost:3000**

---

## 💻 Local Development (Without Docker)

### Backend Setup

```bash
cd backend

# Create & activate venv
python -m venv venv
venv\Scripts\activate       # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Copy env
copy .env.example .env  # Edit with your credentials

# Start PostgreSQL + Redis (via Docker for just the DB)
docker run -d --name pg -e POSTGRES_USER=jobhunter -e POSTGRES_PASSWORD=jobhunter123 -e POSTGRES_DB=jobhunter_db -p 5432:5432 postgres:16-alpine
docker run -d --name redis -p 6379:6379 redis:7-alpine

# Run the API server
uvicorn app.main:app --reload --port 8000
```

### Start Workers (separate terminals)

```bash
# Celery worker (in backend/ with venv active)
celery -A workers.celery_app worker --loglevel=info

# Celery beat scheduler
celery -A workers.celery_app beat --loglevel=info

# Telegram bot
python telegram_bot/bot.py
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
# Opens at http://localhost:3000
```

---

## 📱 Telegram Bot Setup

### Step 1: Create Your Bot
1. Open Telegram → search for **@BotFather**
2. Send `/newbot`
3. Follow prompts → you'll get a **bot token** like `7123456789:AAHxxxxx`

### Step 2: Get Your Chat ID
1. Start a chat with your new bot (click "Start")
2. Search for **@userinfobot** → send `/start`
3. It will reply with your **Chat ID** (e.g. `987654321`)

### Step 3: Configure
Add both to your `.env`:
```ini
TELEGRAM_BOT_TOKEN=7123456789:AAHxxxxx
TELEGRAM_CHAT_ID=987654321
```

### Bot Commands
| Command | Description |
|---|---|
| `/start` | Welcome message |
| `/jobs` | Latest 5 matching jobs |
| `/highmatch` | Jobs with score >75% |
| `/stats` | Dashboard statistics |
| `/applied` | Recent applications |
| `/help` | Show all commands |

---

## 🏗️ Architecture

```
JobFinder_many/
├── backend/                # FastAPI + SQLAlchemy
│   ├── app/
│   │   ├── main.py         # FastAPI entry point
│   │   ├── config.py       # Settings (pydantic-settings)
│   │   ├── database.py     # Async SQLAlchemy engine
│   │   ├── models/         # SQLAlchemy ORM models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── api/            # Route handlers
│   │   │   ├── jobs.py
│   │   │   ├── applications.py
│   │   │   ├── resume.py
│   │   │   ├── analytics.py
│   │   │   └── profile.py
│   │   └── services/
│   │       ├── job_matcher.py   # AI matching engine
│   │       └── resume_parser.py # PDF skill extractor
│   └── requirements.txt
│
├── workers/                # Celery background workers
│   ├── celery_app.py       # Celery + Redis config + beat schedule
│   ├── job_scraper_worker.py     # Orchestrator (every 5 min)
│   ├── job_matcher_worker.py     # Score unmatched jobs
│   ├── telegram_alert_worker.py  # Send alerts + daily digest
│   └── scrapers/
│       ├── base.py          # Shared utils
│       ├── indeed_scraper.py    # RSS feed
│       ├── linkedin_scraper.py  # Public guest API
│       ├── naukri_scraper.py    # JSON-LD + HTML
│       ├── wellfound_scraper.py
│       ├── foundit_scraper.py
│       ├── cutshort_scraper.py
│       └── instahyre_scraper.py
│
├── telegram_bot/
│   └── bot.py              # Interactive bot with 6 commands
│
├── frontend/               # Next.js 14 + TailwindCSS
│   └── src/app/
│       ├── page.tsx         # Dashboard
│       ├── jobs/            # Jobs table with filters
│       ├── pipeline/        # Drag-and-drop Kanban
│       ├── applications/    # Application tracker
│       ├── resume/          # Resume analyzer
│       ├── analytics/       # Charts & insights
│       └── settings/        # Profile & Telegram config
│
├── docker-compose.yml      # Full stack deployment
└── .env.example
```

---

## 🤖 AI Matching Engine

Scoring breakdown for every job:

| Criterion | Weight | Details |
|---|---|---|
| Skill Overlap | **50%** | User skills ∩ Job skills |
| Tech Stack | **20%** | Relevant tech category match |
| Experience Level | **15%** | Junior-friendly scoring |
| Location | **15%** | Karnataka / Remote match |

**Thresholds:**
- Score **> 80%** → Instant Telegram alert
- Score **> 75%** → Marked "High Priority"

---

## 📡 API Documentation

Once the backend is running, visit:
- Swagger UI: **http://localhost:8000/docs**
- ReDoc: **http://localhost:8000/redoc**

Key endpoints:
```
GET  /api/jobs             — List jobs (with filters)
GET  /api/jobs/high-match  — High match jobs
PATCH /api/jobs/{id}/status — Update pipeline status
GET  /api/applications     — All applications
POST /api/applications     — Track a new application
POST /api/resume/upload    — Upload PDF resume
POST /api/resume/analyze   — Compare vs job description
GET  /api/resume/skill-gap — Skill gap analysis
GET  /api/analytics/stats  — Dashboard stats
GET  /health               — Health check
```

---

## 🛡️ Compliance & Ethics

This system:
- ✅ Only accesses **publicly visible** job listings
- ✅ Respects robots.txt on all platforms
- ✅ Uses RSS feeds and public APIs where available
- ✅ **Never automates job applications**
- ✅ Provides official apply links — you apply manually
- ✅ Scans LinkedIn's guest job API (no login required)

---

## 💡 Darshan's Daily Job Hunt Routine

> With your AI + Computer Vision + Full-Stack projects, you're competitive for junior-to-mid developer roles!

1. ✅ Apply to 10 high-match jobs (check `/highmatch`)
2. 📩 Message 5 recruiters on LinkedIn
3. 💻 Push 1 GitHub commit
4. 📄 Improve your portfolio project

---

## 🔧 Useful Commands

```bash
# View all running containers
docker compose ps

# View backend logs
docker compose logs backend -f

# View Celery worker logs
docker compose logs celery-worker -f

# Run scrapers manually (without Docker)
python -c "from workers.scrapers.indeed_scraper import scrape_indeed; print(scrape_indeed())"

# Re-score all jobs via API
curl -X POST http://localhost:8000/api/jobs/rematch

# Run tests
cd backend && pytest tests/ -v
```

---

## 🔮 Roadmap

- [ ] Email digest option (SendGrid)
- [ ] Company career page integration
- [ ] Chrome extension for one-click job tracking
- [ ] Interview prep resource links per job

---

Built with ❤️ for Darshan T · Karnataka, India
