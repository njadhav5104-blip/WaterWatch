# 💧 WaterWatch – Daily Water Consumption Tracker & Conservation Advisor

**Category:** Environment
**Stack:** Python, Django REST Framework, MongoDB (MongoEngine), HTML, CSS, JavaScript, Bootstrap 5

WaterWatch helps users log daily water usage by activity (Bathing, Drinking,
Washing, Cooking, Gardening, etc.), view daily/monthly reports, and receive
personalized water-conservation tips based on how their usage compares to
recommended limits.

---

## 1. Folder Structure

```
waterwatch/
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── waterwatch/                # Django project (settings/urls/wsgi)
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   ├── api/                       # Django app = "api" (models/serializers/views)
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   ├── models.py              # MongoEngine documents (User, DailyWaterLog)
│   │   ├── logic.py               # OOP: UsageLog, ConservationAdvisor
│   │   ├── utils.py               # regex validation, exceptions, threading report
│   │   ├── serializers.py         # DRF serializers
│   │   ├── views.py               # DRF API views
│   │   ├── urls.py                # /api/... routes
│   │   └── management/commands/seed_data.py   # sample data loader
│   ├── templates/                 # frontend (Django templates + Bootstrap)
│   │   ├── base.html
│   │   ├── login.html
│   │   ├── register.html
│   │   ├── dashboard.html
│   │   ├── log_form.html
│   │   ├── monthly_dashboard.html
│   │   └── tips.html
│   └── static/
│       ├── css/style.css
│       └── js/main.js
├── database/
│   ├── schema.md                  # MongoDB schema + aggregation pipelines
│   └── sample_data.py             # raw sample documents
└── README.md
```

---

## 2. Installation Steps

### Prerequisites
- Python 3.10+
- MongoDB running locally (`mongodb://localhost:27017`) or an Atlas URI
- pip / virtualenv

### Steps

```bash
# 1. Clone / unzip the project, then enter backend/
cd waterwatch/backend

# 2. Create & activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure MongoDB connection (optional — defaults to localhost)
export MONGO_URI="mongodb://localhost:27017/waterwatch"   # Windows: set MONGO_URI=...

# 5. Run Django migrations (only needed for Django's own auth/session tables,
#    since app data lives in MongoDB via MongoEngine)
python manage.py migrate

# 6. Load sample data (users + 30 days of logs)
python manage.py seed_data

# 7. Run the development server
python manage.py runserver

# 8. Open the app
# Frontend:  http://127.0.0.1:8000/
# API root:  http://127.0.0.1:8000/api/
```

Sample login (created by `seed_data`):
- **username:** `demo_user`
- **password:** `Demo@1234`

---

## 3. API Endpoints

| Method | Endpoint                              | Description                        |
|--------|----------------------------------------|-------------------------------------|
| POST   | `/api/auth/register/`                 | Register a new user                |
| POST   | `/api/auth/login/`                    | Login, returns auth token          |
| POST   | `/api/logs/`                          | Add a water usage entry            |
| PUT    | `/api/logs/<log_id>/`                 | Update a water usage entry         |
| DELETE | `/api/logs/<log_id>/`                 | Delete a water usage entry         |
| GET    | `/api/logs/daily/?date=YYYY-MM-DD`    | Daily report for a user            |
| GET    | `/api/logs/monthly/?year=YYYY&month=M`| Monthly report (aggregation)       |
| GET    | `/api/tips/`                          | Conservation tips + score          |

All endpoints except register/login require the `Authorization: Token <key>` header.

Full request/response examples are in `database/schema.md`.

---

## 4. Core Python / OOP Concepts Used

- **Lists** — `UsageLog.entries` stores each day's usage dicts.
- **Dictionaries** — `ACTIVITY_RATES` maps activity → typical litres.
- **List comprehensions** — monthly totals: `sum(e["litres"] for e in entries if ...)`.
- **`math` module** — `math.ceil`/`fsum` used for average daily usage.
- **`datetime` module** — date-wise & month-wise grouping of logs.
- **`re` module** — regex validation of numeric litre input.
- **Exception handling** — custom `InvalidUsageError` for negative/invalid input.
- **`threading`** — `ReportGenerator` builds monthly reports on a background thread.
- **OOP** — `UsageLog` and `ConservationAdvisor` classes (see `api/logic.py`).

---

## 5. Notes

- MongoDB access uses **MongoEngine** documents (`api/models.py`) for a clean
  ODM layer, and raw **PyMongo aggregation pipelines** (`api/logic.py`) for the
  monthly/aggregate reports as required.
- Django's default auth/session DB (SQLite, `db.sqlite3`) is used only for
  DRF Token auth bookkeeping; **all user & water-log data lives in MongoDB**.
- Frontend is server-rendered Django templates + Bootstrap 5 + vanilla JS
  (Chart.js for the monthly usage chart) — fully responsive.
