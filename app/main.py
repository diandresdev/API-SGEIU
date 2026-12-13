"""
main.py
Punto de entrada principal de la API REST de SIGEIU (Web Móvil).
Configura la aplicación FastAPI, middlewares (como CORS), archivos estáticos y rutas base.
"""

import logging
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.db.connection import get_db_cursor
from app.routers import auth as auth_router
from app.routers import catalogos as catalogos_router
from app.routers import evidencias as evidencias_router
from app.routers import incidencias as incidencias_router

if not logging.getLogger().handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=sys.stderr,
    )

logger = logging.getLogger("sigeiu.api")

if settings.APP_ENV == "production":
    if settings.JWT_SECRET_KEY == "cambia-esta-clave-en-produccion":
        logger.warning("JWT_SECRET_KEY usa el valor por defecto en producción; define un secreto seguro.")
    if not settings.CORS_ORIGINS or settings.CORS_ORIGINS == ["*"]:
        logger.warning("CORS_ORIGINS está abierto ('*') en producción; configura el origen exacto de Vercel.")

app = FastAPI(
    title="SIGEIU API - Web Móvil",
    version="1.0.0",
    description="API para registro, autenticación y seguimiento de incidencias ciudadanas en SIGEIU.",
)

# Permite que la PWA (hospedada en otro origen/puerto) realice peticiones a esta API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS if settings.CORS_ORIGINS else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directorio físico de evidencias (por defecto API-SIGEIU/uploads o UPLOADS_DIR en Render)
settings.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(settings.UPLOADS_DIR)), name="uploads")


@app.get("/health", tags=["Sistema"])
def health_check():
    """
    Endpoint de verificación de salud: comprueba que la API responde
    y que puede ejecutar una consulta simple contra la base de datos.
    """
    with get_db_cursor(autocommit=True) as (_, cur):
        cur.execute("SELECT 1")
        cur.fetchone()
    return {"status": "ok", "db": "connected"}


app.include_router(auth_router.router)
app.include_router(catalogos_router.router)
app.include_router(incidencias_router.router)
app.include_router(evidencias_router.router)