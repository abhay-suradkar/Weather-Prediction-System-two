from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from backend.database import get_db
from backend.auth import get_current_user

router = APIRouter(prefix="/api/user", tags=["user"])


class PrefsBody(BaseModel):
    unit: Optional[str]         = None
    default_city: Optional[str] = None
    theme: Optional[str]        = None


@router.get("/search-history", summary="Get last 20 searches")
def get_search_history(current_user=Depends(get_current_user)):
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM search_history WHERE user_id = ? ORDER BY searched_at DESC LIMIT 20",
            (current_user["id"],),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.delete("/search-history", summary="Clear all search history")
def clear_search_history(current_user=Depends(get_current_user)):
    conn = get_db()
    try:
        conn.execute("DELETE FROM search_history WHERE user_id = ?", (current_user["id"],))
        conn.commit()
        return {"success": True}
    finally:
        conn.close()


@router.get("/preferences", summary="Get user preferences")
def get_preferences(current_user=Depends(get_current_user)):
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM user_preferences WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
        return dict(row) if row else {}
    finally:
        conn.close()


@router.put("/preferences", summary="Update user preferences")
def update_preferences(body: PrefsBody, current_user=Depends(get_current_user)):
    conn = get_db()
    try:
        conn.execute("""
            INSERT INTO user_preferences (user_id, unit, default_city, theme, updated_at)
            VALUES (?, ?, ?, ?, datetime('now'))
            ON CONFLICT(user_id) DO UPDATE SET
                unit         = COALESCE(excluded.unit,  unit),
                default_city = excluded.default_city,
                theme        = COALESCE(excluded.theme, theme),
                updated_at   = datetime('now')
        """, (current_user["id"], body.unit or "metric", body.default_city, body.theme or "dark"))
        conn.commit()
        return {"success": True}
    finally:
        conn.close()


@router.get("/alerts", summary="Get weather alerts for this user")
def get_alerts(current_user=Depends(get_current_user)):
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM alerts_log WHERE user_id = ? ORDER BY logged_at DESC LIMIT 50",
            (current_user["id"],),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.patch("/alerts/{alert_id}/read", summary="Mark one alert as read")
def mark_alert_read(alert_id: int, current_user=Depends(get_current_user)):
    conn = get_db()
    try:
        conn.execute(
            "UPDATE alerts_log SET is_read = 1 WHERE id = ? AND user_id = ?",
            (alert_id, current_user["id"]),
        )
        conn.commit()
        return {"success": True}
    finally:
        conn.close()


@router.patch("/alerts/read-all", summary="Mark all alerts as read")
def mark_all_read(current_user=Depends(get_current_user)):
    conn = get_db()
    try:
        conn.execute("UPDATE alerts_log SET is_read = 1 WHERE user_id = ?", (current_user["id"],))
        conn.commit()
        return {"success": True}
    finally:
        conn.close()
