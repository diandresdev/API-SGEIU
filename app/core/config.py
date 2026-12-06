import os
from dotenv import load_dotenv

load_dotenv()


def _to_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "si", "sí")


class Settings:
    APP_ENV: str = os.getenv("APP_ENV", "development")
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "*").split(",")
        if origin.strip()
    ]

    DB_DRIVER: str = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    DB_SERVER: str = os.getenv("DB_SERVER", "localhost")
    DB_NAME: str = os.getenv("DB_NAME", "IncidenciasMunicipalesDB")
    DB_TRUSTED_CONNECTION: bool = _to_bool(os.getenv("DB_TRUSTED_CONNECTION"), False)
    DB_USER: str = os.getenv("DB_USER", "")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    DB_TRUST_SERVER_CERTIFICATE: bool = _to_bool(
        os.getenv("DB_TRUST_SERVER_CERTIFICATE"), True
    )
    DB_TIMEOUT: int = int(os.getenv("DB_TIMEOUT", "15"))

    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "cambia-esta-clave-en-produccion")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))


settings = Settings()