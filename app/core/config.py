"""
config.py
Centraliza la lectura de variables de entorno para la API de SIGEIU.
Evita tener contraseñas, cadenas de conexión o secretos escritos en el código.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Carga variables desde API-SIGEIU/.env si existe en el entorno local
load_dotenv(BASE_DIR / ".env")


def _to_bool(value: str | None, default: bool = False) -> bool:
    """Convierte valores de texto de variables de entorno (como 'true', '1', 'yes') a booleano."""
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "si", "sí")


def _resolve_uploads_dir() -> Path:
    """Resuelve la carpeta de archivos subidos (configurable para Render Persistent Disk)."""
    raw = os.getenv("UPLOADS_DIR", "").strip()
    if raw:
        path = Path(raw)
        return path if path.is_absolute() else (BASE_DIR / path).resolve()
    return (BASE_DIR / "uploads").resolve()


class Settings:
    """Configuración general de la aplicación y conexión a base de datos."""

    # Entorno de ejecución (ej. development, staging, production)
    APP_ENV: str = os.getenv("APP_ENV", "development").strip().lower()

    # Orígenes permitidos para CORS (necesario para que la PWA en otro dominio/puerto consuma la API)
    CORS_ORIGINS: list[str] = [
        origin.strip().rstrip("/")
        for origin in os.getenv("CORS_ORIGINS", "*").split(",")
        if origin.strip()
    ]

    # Directorio físico para archivos estáticos montados en /uploads
    UPLOADS_DIR: Path = _resolve_uploads_dir()

    # Parámetros de conexión a SQL Server / Azure SQL Database
    DB_DRIVER: str = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    DB_SERVER: str = os.getenv("DB_SERVER", "localhost")
    DB_NAME: str = os.getenv("DB_NAME", "IncidenciasMunicipalesDB")

    # En la nube (Azure SQL) se usa autenticación SQL (usuario/contraseña), no autenticación de Windows
    DB_TRUSTED_CONNECTION: bool = _to_bool(os.getenv("DB_TRUSTED_CONNECTION"), False)
    DB_USER: str = os.getenv("DB_USER", "")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")

    # Controla cifrado TLS y confianza en el certificado del servidor SQL
    DB_ENCRYPT: str = os.getenv("DB_ENCRYPT", "").strip()
    DB_TRUST_SERVER_CERTIFICATE: bool = _to_bool(
        os.getenv("DB_TRUST_SERVER_CERTIFICATE"), True
    )

    # Tiempo máximo de espera (en segundos) al intentar conectar a la base de datos
    DB_TIMEOUT: int = int(os.getenv("DB_TIMEOUT", "15"))

    # Configuración de tokens JWT para sesiones de ciudadanos en la PWA
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "cambia-esta-clave-en-produccion")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))  # 24 horas


# Instancia única de configuración importada por el resto del proyecto
settings = Settings()