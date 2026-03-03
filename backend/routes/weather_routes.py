import json
import httpx
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Depends, Query
from backend.database import get_db
from backend.auth import get_current_user
from backend.config import OPENWEATHER_API_KEY, OWM_BASE, CACHE_TTL_MINUTES

router = APIRouter(prefix="/api/weather", tags=["weather"])


# ── Cache helpers ────────────────────────────────────────────────

def _get_cache(city_key: str):
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM weather_cache WHERE city_key = ?", (city_key,)
        ).fetchone()
        if not row:
            return None
        if datetime.utcnow() > datetime.fromisoformat(row["expires_at"]):
            conn.execute("DELETE FROM weather_cache WHERE city_key = ?", (city_key,))
            conn.commit()
            return None
        return {"weather": json.loads(row["weather_json"]), "forecast": json.loads(row["forecast_json"])}
    finally:
        conn.close()


def _save_cache(city_key, city, country, lat, lon, weather, forecast):
    expires = (datetime.utcnow() + timedelta(minutes=CACHE_TTL_MINUTES)).isoformat()
    conn = get_db()
    try:
        conn.execute("""
            INSERT INTO weather_cache
                (city_key, city, country, lat, lon, weather_json, forecast_json, expires_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(city_key) DO UPDATE SET
                weather_json  = excluded.weather_json,
                forecast_json = excluded.forecast_json,
                fetched_at    = datetime('now'),
                expires_at    = excluded.expires_at
        """, (city_key, city, country, lat, lon,
              json.dumps(weather), json.dumps(forecast), expires))
        conn.commit()
    finally:
        conn.close()


def _save_history(weather: dict):
    w = weather
    conn = get_db()
    try:
        conn.execute("""
            INSERT INTO weather_history
                (city, country, temperature, feels_like, temp_min, temp_max,
                 humidity, pressure, wind_speed, wind_direction,
                 condition, condition_code, clouds, visibility)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            w["name"],
            w["sys"].get("country", ""),
            w["main"]["temp"],
            w["main"].get("feels_like"),
            w["main"].get("temp_min"),
            w["main"].get("temp_max"),
            w["main"].get("humidity"),
            w["main"].get("pressure"),
            w["wind"].get("speed"),
            w["wind"].get("deg", 0),
            w["weather"][0]["description"],
            w["weather"][0]["id"],
            w["clouds"].get("all"),
            w.get("visibility", 0),
        ))
        conn.commit()
    finally:
        conn.close()


def _log_search(user_id, city, country, found: int):
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO search_history (user_id, city, country, result_found) VALUES (?,?,?,?)",
            (user_id, city, country, found),
        )
        conn.commit()
    finally:
        conn.close()


def _check_alerts(user_id: int, weather: dict):
    temp     = weather["main"]["temp"]
    wind_kmh = weather["wind"].get("speed", 0) * 3.6
    code     = weather["weather"][0]["id"]
    city     = weather["name"]
    country  = weather["sys"].get("country", "")
    alerts   = []

    if temp >= 40:
        alerts.append(("heat",   f"Extreme heat: {temp:.1f}°C in {city}",        "severe"))
    elif temp >= 35:
        alerts.append(("heat",   f"High temperature: {temp:.1f}°C in {city}",    "moderate"))
    if temp <= 0:
        alerts.append(("freeze", f"Freezing temperature: {temp:.1f}°C in {city}", "moderate"))
    if wind_kmh >= 60:
        alerts.append(("wind",   f"Strong wind: {wind_kmh:.0f} km/h in {city}",  "severe"))
    if 200 <= code < 300:
        alerts.append(("storm",  f"Thunderstorm in {city}",                       "severe"))
    if code == 781:
        alerts.append(("tornado",f"Tornado warning in {city}!",                   "extreme"))

    if alerts:
        conn = get_db()
        try:
            for atype, msg, severity in alerts:
                conn.execute(
                    "INSERT INTO alerts_log (user_id, city, country, alert_type, message, severity) VALUES (?,?,?,?,?,?)",
                    (user_id, city, country, atype, msg, severity),
                )
            conn.commit()
        finally:
            conn.close()


# ── Routes ───────────────────────────────────────────────────────

@router.get("/city/{city}", summary="Get weather by city name")
async def weather_by_city(city: str, current_user=Depends(get_current_user)):
    city_key = city.lower().replace(" ", "_")
    cached   = _get_cache(city_key)

    if cached:
        _log_search(current_user["id"], cached["weather"]["name"], cached["weather"]["sys"].get("country", ""), 1)
        return {**cached, "from_cache": True}

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            w_res = await client.get(f"{OWM_BASE}/weather",
                                     params={"q": city, "appid": OPENWEATHER_API_KEY, "units": "metric"})
            f_res = await client.get(f"{OWM_BASE}/forecast",
                                     params={"q": city, "appid": OPENWEATHER_API_KEY, "units": "metric"})

        if w_res.status_code == 404:
            _log_search(current_user["id"], city, None, 0)
            raise HTTPException(404, "City not found")

        w_res.raise_for_status()
        weather  = w_res.json()
        forecast = f_res.json()

        _save_cache(city_key, weather["name"], weather["sys"].get("country", ""),
                    weather["coord"]["lat"], weather["coord"]["lon"], weather, forecast)
        _save_history(weather)
        _check_alerts(current_user["id"], weather)
        _log_search(current_user["id"], weather["name"], weather["sys"].get("country", ""), 1)

        return {"weather": weather, "forecast": forecast, "from_cache": False}

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(500, f"Weather API error: {exc}")


@router.get("/coords", summary="Get weather by GPS coordinates")
async def weather_by_coords(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    current_user=Depends(get_current_user),
):
    city_key = f"coords_{round(lat,2)}_{round(lon,2)}"
    cached   = _get_cache(city_key)

    if cached:
        _log_search(current_user["id"], cached["weather"]["name"], cached["weather"]["sys"].get("country", ""), 1)
        return {**cached, "from_cache": True}

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            w_res = await client.get(f"{OWM_BASE}/weather",
                                     params={"lat": lat, "lon": lon, "appid": OPENWEATHER_API_KEY, "units": "metric"})
            f_res = await client.get(f"{OWM_BASE}/forecast",
                                     params={"lat": lat, "lon": lon, "appid": OPENWEATHER_API_KEY, "units": "metric"})

        weather  = w_res.json()
        forecast = f_res.json()

        _save_cache(city_key, weather["name"], weather["sys"].get("country", ""), lat, lon, weather, forecast)
        _save_history(weather)
        _check_alerts(current_user["id"], weather)
        _log_search(current_user["id"], weather["name"], weather["sys"].get("country", ""), 1)

        return {"weather": weather, "forecast": forecast, "from_cache": False}

    except Exception as exc:
        raise HTTPException(500, f"Weather API error: {exc}")


@router.get("/history/{city}", summary="Get stored weather history for a city")
def city_history(city: str, current_user=Depends(get_current_user)):
    conn = get_db()
    try:
        rows = conn.execute("""
            SELECT * FROM weather_history
            WHERE LOWER(city) = LOWER(?)
            ORDER BY recorded_at DESC
            LIMIT 72
        """, (city,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
