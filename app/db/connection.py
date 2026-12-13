"""
connection.py
Maneja la conexión hacia SQL Server / Azure SQL Database mediante pyodbc.
Incluye reintentos ante errores operativos para tolerar el encendido/despertar de bases gratuitas.
"""

from contextlib import contextmanager
import time
import pyodbc

from app.core.config import settings


def _build_conn_str() -> str:
    """Construye la cadena de conexión ODBC a partir de las variables de entorno."""
    partes = [
        f"DRIVER={{{settings.DB_DRIVER}}}",
        f"SERVER={settings.DB_SERVER}",
        f"DATABASE={settings.DB_NAME}",
    ]

    if settings.DB_TRUSTED_CONNECTION:
        # Útil en entornos locales con SQL Server y autenticación integrada de Windows
        partes.append("Trusted_Connection=yes")
    else:
        # Requerido para Azure SQL Database o servidores con autenticación SQL
        partes.append(f"UID={settings.DB_USER}")
        partes.append(f"PWD={settings.DB_PASSWORD}")
 
    if settings.DB_ENCRYPT:
        partes.append(f"Encrypt={settings.DB_ENCRYPT}")

    cert = "yes" if settings.DB_TRUST_SERVER_CERTIFICATE else "no"
    partes.append(f"TrustServerCertificate={cert}")
    return ";".join(partes) + ";"


def obtener_conexion(reintentos: int = 2, espera_segundos: float = 2.0) -> pyodbc.Connection:
    """
    Abre una conexión pyodbc a la base de datos.
    Si la base gratuita estuvo pausada y tarda en responder, reintenta antes de fallar.
    """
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
    """
    Context manager que entrega (conexion, cursor) y garantiza el cierre de recursos.
    - Si autocommit=False: hace commit si todo sale bien, o rollback si ocurre un error.
    - Si autocommit=True: útil para consultas de lectura simples o health checks.
    """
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