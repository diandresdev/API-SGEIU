"""
main.py
Punto de entrada principal de la API REST de SIGEIU (Web Móvil).
Configura la aplicación FastAPI, middlewares (como CORS) y rutas base.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.connection import get_db_cursor
from app.routers import auth as auth_router
from app.routers import auth as auth_router
from app.routers import catalogos as catalogos_router
from app.routers import incidencias as incidencias_router
from app.routers import auth as auth_router
from app.routers import catalogos as catalogos_router
from app.routers import incidencias as incidencias_router
from app.routers import evidencias as evidencias_router

app = FastAPI(
    title="SIGEIU API - Web Móvil",
    version="1.0.0",
    description="API para registro, autenticación y seguimiento de incidencias ciudadanas en SIGEIU.",
)

# Permite que la PWA (hospedada en otro origen/puerto) realice peticiones a esta API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS if settings.CORS_ORIGINS != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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

# ... después de crear `app` y configurar CORS:
app.include_router(auth_router.router)

app.include_router(auth_router.router)
app.include_router(catalogos_router.router)
app.include_router(incidencias_router.router)
app.include_router(auth_router.router)
app.include_router(catalogos_router.router)
app.include_router(incidencias_router.router)
app.include_router(evidencias_router.router)