from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.connection import get_db_cursor

app = FastAPI(
    title="SIGEIU API - Web Móvil",
    version="1.0.0",
    description="API ciudadana para registro y seguimiento de incidencias urbanas.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS if settings.CORS_ORIGINS != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    with get_db_cursor(autocommit=True) as (_, cur):
        cur.execute("SELECT 1")
        cur.fetchone()
    return {"status": "ok", "db": "connected"}