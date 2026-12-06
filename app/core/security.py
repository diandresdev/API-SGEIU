from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import jwt

from app.core.config import settings

ITERACIONES = 240000


def generar_hash(clave: str) -> str:
    if not clave or len(clave) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres.")
    sal = os.urandom(16)
    derivada = hashlib.pbkdf2_hmac(
        "sha256", clave.encode("utf-8"), sal, ITERACIONES
    )
    return f"pbkdf2_sha256${ITERACIONES}${sal.hex()}${derivada.hex()}"


def verificar_clave(clave: str, valor_hash: str) -> bool:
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
        return False


def crear_token_acceso(payload: dict, minutos_expiracion: int | None = None) -> str:
    exp_minutos = minutos_expiracion or settings.JWT_EXPIRE_MINUTES
    expira = datetime.now(timezone.utc) + timedelta(minutes=exp_minutos)
    datos = {**payload, "exp": expira}
    return jwt.encode(datos, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decodificar_token(token: str) -> dict:
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )