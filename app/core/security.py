"""
security.py
Funciones de seguridad para la API ciudadana de SIGEIU:
1. Hashing y verificación de contraseñas compatible con el sistema de escritorio Tkinter.
2. Creación y validación de tokens JWT para autenticar peticiones desde la PWA.
"""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import jwt

from app.core.config import settings

# Se mantienen 240,000 iteraciones y PBKDF2-HMAC-SHA256 para compatibilidad total con el escritorio
ITERACIONES = 240000


def generar_hash(clave: str) -> str:
    """
    Genera un hash seguro con sal aleatoria de 16 bytes.
    Formato: pbkdf2_sha256$<iteraciones>$<sal_hex>$<hash_hex>
    """
    if not clave or len(clave) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres.")

    # Genera 16 bytes aleatorios para que dos usuarios con la misma clave tengan hashes distintos
    sal = os.urandom(16)
    derivada = hashlib.pbkdf2_hmac(
        "sha256",
        clave.encode("utf-8"),
        sal,
        ITERACIONES,
    )
    return f"pbkdf2_sha256${ITERACIONES}${sal.hex()}${derivada.hex()}"


def verificar_clave(clave: str, valor_hash: str) -> bool:
    """
    Verifica una contraseña plana contra un hash almacenado en base de datos.
    Usa comparación en tiempo constante (hmac.compare_digest) para prevenir ataques de temporización.
    """
    try:
        algoritmo, iteraciones, sal, esperado = valor_hash.split("$")
        if algoritmo != "pbkdf2_sha256":
            return False

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            clave.encode("utf-8"),
            bytes.fromhex(sal),
            int(iteraciones),
        ).hex()
        return hmac.compare_digest(actual, esperado)
    except Exception:
        # Si el hash está mal formado o vacío, se rechaza de forma segura
        return False


def crear_token_acceso(payload: dict, minutos_expiracion: int | None = None) -> str:
    """
    Genera un token JWT firmado con fecha de expiración.
    En 'payload' se suele incluir el identificador del ciudadano (ej. sub, dni, tipo='ciudadano').
    """
    exp_minutos = minutos_expiracion or settings.JWT_EXPIRE_MINUTES
    expira = datetime.now(timezone.utc) + timedelta(minutes=exp_minutos)
    datos = {**payload, "exp": expira}
    return jwt.encode(datos, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decodificar_token(token: str) -> dict:
    """
    Valida la firma y expiración de un token JWT y devuelve su contenido (payload).
    Lanza excepción de PyJWT si el token es inválido o ha expirado.
    """
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )