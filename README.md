# StudyFlow — Smart Study Planner

StudyFlow is a Django web application that helps students plan study sessions, track progress, and receive data-driven recommendations using rule-based logic and spaced repetition.

## Problem

Students often struggle to decide what to study next, which topics need review, and how to balance time across subjects. StudyFlow solves this by turning study logs into actionable daily plans.

## Smart features

- **Rule-based daily plan** — prioritizes due reviews, weak topics, neglected topics, and subject balance
- **Spaced repetition** — adjusts review intervals based on session confidence scores (SM-2 inspired)
- **Analytics dashboard** — study streak, hours per subject chart, weak topic widgets

## Tech stack

- Django 5.x
- SQLite (local development)
- PostgreSQL (production via `DATABASE_URL`)
- Bootstrap 5 + Chart.js
- WhiteNoise for static files

## Local setup

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
copy .env.example .env       # Windows
# cp .env.example .env       # macOS/Linux

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ and register a new account.

## Running tests

```bash
python manage.py test
```

## Environment variables

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | Django secret key (required in production) |
| `DEBUG` | `True` for development, `False` for production |
| `ALLOWED_HOSTS` | Comma-separated hostnames |
| `DATABASE_URL` | PostgreSQL connection string (optional locally) |

## Deployment (Render)

1. Push this repository to GitHub.
2. Create a new **Web Service** on [Render](https://render.com).
3. Set build command: `./build.sh`
4. Set start command: `gunicorn config.wsgi:application`
5. Add environment variables from `.env.example` and set `DEBUG=False`.
6. Attach a PostgreSQL database and set `DATABASE_URL`.

A `render.yaml` blueprint is included for one-click deploy configuration.

## Project structure

```
accounts/         User registration and login
planner/          Subjects, topics, study sessions
recommendations/  Smart recommendation engine
analytics/        Dashboard and charts
templates/        HTML templates
static/           CSS assets
```

## License

MIT — for educational use.
