"""
Æther Weather Prediction System — FastAPI Backend
=================================================
Run with:  python -m backend.main
Opens:     http://localhost:8000

The SQLite database is created automatically at:
    aether/backend/weather.db
Open it in  DB Browser for SQLite  to inspect all 7 tables.
"""

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from backend.database import init_db
from backend.routes.auth_routes     import router as auth_router
from backend.routes.weather_routes  import router as weather_router
from backend.routes.location_routes import router as location_router
from backend.routes.user_routes     import router as user_router

# ── Initialise database (creates weather.db + all 7 tables) ─────
init_db()

# ── FastAPI app ──────────────────────────────────────────────────
app = FastAPI(
    title="Æther Weather API",
    version="1.0.0",
    description="Weather Prediction System — FastAPI + SQLite backend",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register API routers ─────────────────────────────────────────
app.include_router(auth_router)
app.include_router(weather_router)
app.include_router(location_router)
app.include_router(user_router)


@app.get("/api/health")
def health():
    from datetime import datetime
    from backend.database import DB_PATH
    return {
        "status": "ok",
        "time": datetime.utcnow().isoformat(),
        "database": DB_PATH,
    }


# ── Serve static frontend files ──────────────────────────────────
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

app.mount("/css",   StaticFiles(directory=os.path.join(STATIC_DIR, "css")),   name="css")
app.mount("/js",    StaticFiles(directory=os.path.join(STATIC_DIR, "js")),    name="js")
app.mount("/pages", StaticFiles(directory=os.path.join(STATIC_DIR, "pages")), name="pages")


@app.get("/", include_in_schema=False)
def serve_index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


# ── Entry point ──────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    print("\n🌤️  Æther Weather Prediction System")
    print("━" * 40)
    print("   Frontend  →  http://localhost:8000")
    print("   API docs  →  http://localhost:8000/docs")
    from backend.database import DB_PATH
    print(f"   Database  →  {DB_PATH}")
    print("━" * 40 + "\n")
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
