from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from backend.database import get_db
from backend.auth import get_current_user

router = APIRouter(prefix="/api/locations", tags=["locations"])


class LocationBody(BaseModel):
    city: str
    country: str = ""
    country_code: str = ""
    lat: float
    lon: float


@router.get("/", summary="Get all saved locations for the current user")
def get_locations(current_user=Depends(get_current_user)):
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM locations WHERE user_id = ? ORDER BY is_favourite DESC, added_at DESC",
            (current_user["id"],),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@router.post("/", summary="Save a new location")
def add_location(body: LocationBody, current_user=Depends(get_current_user)):
    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO locations (user_id, city, country, country_code, lat, lon) VALUES (?,?,?,?,?,?)",
            (current_user["id"], body.city.strip(), body.country.strip(),
             body.country_code.strip(), body.lat, body.lon),
        )
        conn.commit()
        return {"id": cur.lastrowid, "city": body.city, "country": body.country,
                "lat": body.lat, "lon": body.lon, "is_favourite": 0}
    except Exception as exc:
        conn.rollback()
        if "UNIQUE" in str(exc):
            raise HTTPException(409, "Location already saved")
        raise HTTPException(500, str(exc))
    finally:
        conn.close()


@router.patch("/{loc_id}/favourite", summary="Toggle favourite flag")
def toggle_favourite(loc_id: int, current_user=Depends(get_current_user)):
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM locations WHERE id = ? AND user_id = ?",
            (loc_id, current_user["id"]),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Location not found")
        new_val = 0 if row["is_favourite"] else 1
        conn.execute("UPDATE locations SET is_favourite = ? WHERE id = ?", (new_val, loc_id))
        conn.commit()
        return {"id": loc_id, "is_favourite": new_val}
    finally:
        conn.close()


@router.delete("/{loc_id}", summary="Delete a saved location")
def delete_location(loc_id: int, current_user=Depends(get_current_user)):
    conn = get_db()
    try:
        result = conn.execute(
            "DELETE FROM locations WHERE id = ? AND user_id = ?",
            (loc_id, current_user["id"]),
        )
        conn.commit()
        if result.rowcount == 0:
            raise HTTPException(404, "Location not found")
        return {"success": True}
    finally:
        conn.close()
