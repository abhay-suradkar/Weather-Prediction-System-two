# 🌤️ Æther — Weather Prediction System
### Python FastAPI + SQLite + Pure HTML / CSS / Vanilla JS

---

## 🚀 How to Run

```bash
# 1. Go to the project root (where this README is)
cd aether

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start the server  ← THE ONLY COMMAND YOU NEED
python -m backend.main
```

Then open **http://localhost:8000** in your browser.

---

## 🗄️ SQLite Database

The database is created automatically the first time you run the server:

```
aether/backend/weather.db
```

**To view it:**
1. Download **DB Browser for SQLite** → https://sqlitebrowser.org
2. Open `aether/backend/weather.db`
3. Click **Browse Data** to see all 7 tables with live data

### 7 Tables

| Table | Contents |
|---|---|
| `users` | Registered accounts (id, username, email, hashed password) |
| `locations` | Saved cities per user (lat, lon, is_favourite) |
| `search_history` | Every city search with timestamp |
| `weather_cache` | API response cache (TTL 30 min, shared) |
| `weather_history` | Real weather snapshot per city each fetch |
| `user_preferences` | Unit (°C/°F), default city, theme per user |
| `alerts_log` | Severe weather events auto-detected |

---

## 📁 Project Structure

```
aether/
├── requirements.txt
├── README.md
├── __init__.py
└── backend/
    ├── __init__.py
    ├── main.py           ← entry point  (python -m backend.main)
    ├── database.py       ← SQLite setup, creates weather.db
    ├── auth.py           ← JWT + bcrypt
    ├── config.py         ← API keys, settings
    ├── weather.db        ← created automatically on first run
    ├── routes/
    │   ├── __init__.py
    │   ├── auth_routes.py
    │   ├── weather_routes.py
    │   ├── location_routes.py
    │   └── user_routes.py
    └── static/           ← frontend served by FastAPI
        ├── index.html    ← Dashboard
        ├── css/style.css
        ├── js/utils.js
        └── pages/
            ├── login.html
            ├── register.html
            ├── locations.html
            ├── history.html
            └── alerts.html
```

---

## 🌐 Pages

| URL | Page |
|---|---|
| http://localhost:8000/ | Dashboard |
| http://localhost:8000/pages/login.html | Login |
| http://localhost:8000/pages/register.html | Register |
| http://localhost:8000/pages/locations.html | Saved Locations |
| http://localhost:8000/pages/history.html | Weather History |
| http://localhost:8000/pages/alerts.html | Weather Alerts |
| http://localhost:8000/docs | FastAPI Swagger docs |

---

## 🔑 API Endpoints

```
POST /api/auth/register
POST /api/auth/login
GET  /api/auth/me

GET  /api/weather/city/{city}
GET  /api/weather/coords?lat=&lon=
GET  /api/weather/history/{city}

GET    /api/locations
POST   /api/locations
PATCH  /api/locations/{id}/favourite
DELETE /api/locations/{id}

GET    /api/user/search-history
DELETE /api/user/search-history
GET    /api/user/preferences
PUT    /api/user/preferences
GET    /api/user/alerts
PATCH  /api/user/alerts/{id}/read
PATCH  /api/user/alerts/read-all

GET  /api/health   ← shows database path
```

---

## ✨ Features

- 🔐 JWT Authentication — Register / Login / Logout
- 🌍 Search any city worldwide
- 📍 GPS current location
- 🌡️ Full current conditions
- ⏱️ 24 h hourly forecast
- 📅 5-day future + 5-day past forecast tabs
- 📊 Real weather history table (reads from SQLite)
- 🔔 Auto-detected alerts (heat / freeze / storm / wind / tornado)
- ⭐ Save & favourite locations
- 🔄 °C / °F toggle
- 💾 30-minute API caching in SQLite
- 🧹 Auto-cleanup of expired cache
