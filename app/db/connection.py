from contextlib import contextmanager
import time
import pyodbc

from app.core.config import settings


def _build_conn_str() -> str:
    partes = [
        f"DRIVER={{{settings.DB_DRIVER}}}",
        f"SERVER={settings.DB_SERVER}",
        f"DATABASE={settings.DB_NAME}",
    ]
    if settings.DB_TRUSTED_CONNECTION:
        partes.append("Trusted_Connection=yes")
    else:
        partes.append(f"UID={settings.DB_USER}")
        partes.append(f"PWD={settings.DB_PASSWORD}")

    cert = "yes" if settings.DB_TRUST_SERVER_CERTIFICATE else "no"
    partes.append(f"TrustServerCertificate={cert}")
    return ";".join(partes) + ";"


def obtener_conexion(reintentos: int = 2, espera_segundos: float = 2.0) -> pyodbc.Connection:
    conn_str = _build_conn_str()
    ultimo_error = None

    for intento in range(reintentos + 1):
        try:
            return pyodbc.connect(conn_str, timeout=settings.DB_TIMEOUT)
        except pyodbc.OperationalError as exc:
            ultimo_error = exc
            if intento < reintentos:
                time.sleep(espera_segundos)
            else:
                raise

    raise ultimo_error


@contextmanager
def get_db_cursor(autocommit: bool = False):
    con = obtener_conexion()
    try:
        con.autocommit = autocommit
        cur = con.cursor()
        yield con, cur
        if not autocommit:
            con.commit()
    except Exception:
        if not autocommit:
            con.rollback()
        raise
    finally:
        con.close()