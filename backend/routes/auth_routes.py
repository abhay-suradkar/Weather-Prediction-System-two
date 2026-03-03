from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from backend.database import get_db
from backend.auth import hash_password, verify_password, create_token, get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterBody(BaseModel):
    username: str
    email: str
    password: str


class LoginBody(BaseModel):
    email: str
    password: str


@router.post("/register", summary="Create a new account")
def register(body: RegisterBody):
    if len(body.password) < 6:
        raise HTTPException(400, "Password must be at least 6 characters")
    if not body.username.strip():
        raise HTTPException(400, "Username is required")

    conn = get_db()
    try:
        hashed = hash_password(body.password)
        cur = conn.execute(
            "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
            (body.username.strip(), body.email.strip().lower(), hashed),
        )
        user_id = cur.lastrowid
        # create default preferences row
        conn.execute("INSERT INTO user_preferences (user_id) VALUES (?)", (user_id,))
        conn.commit()
        token = create_token({"id": user_id, "username": body.username.strip(), "email": body.email.strip().lower()})
        return {"token": token, "user": {"id": user_id, "username": body.username.strip(), "email": body.email.strip().lower()}}
    except Exception as exc:
        conn.rollback()
        if "UNIQUE" in str(exc):
            raise HTTPException(409, "Username or email already exists")
        raise HTTPException(500, str(exc))
    finally:
        conn.close()


@router.post("/login", summary="Login and get JWT token")
def login(body: LoginBody):
    conn = get_db()
    try:
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (body.email.strip().lower(),)
        ).fetchone()
        if not user or not verify_password(body.password, user["password"]):
            raise HTTPException(401, "Invalid credentials")
        conn.execute("UPDATE users SET last_login = datetime('now') WHERE id = ?", (user["id"],))
        conn.commit()
        token = create_token({"id": user["id"], "username": user["username"], "email": user["email"]})
        return {
            "token": token,
            "user": {"id": user["id"], "username": user["username"], "email": user["email"], "last_login": user["last_login"]},
        }
    finally:
        conn.close()


@router.get("/me", summary="Get current user profile")
def get_me(current_user=Depends(get_current_user)):
    conn = get_db()
    try:
        user = conn.execute(
            "SELECT id, username, email, created_at, last_login FROM users WHERE id = ?",
            (current_user["id"],),
        ).fetchone()
        prefs = conn.execute(
            "SELECT * FROM user_preferences WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
        if not user:
            raise HTTPException(404, "User not found")
        return {"user": dict(user), "preferences": dict(prefs) if prefs else {}}
    finally:
        conn.close()
