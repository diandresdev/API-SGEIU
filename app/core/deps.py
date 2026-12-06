"""
deps.py
Dependencias compartidas de FastAPI para validar tokens JWT y obtener
al ciudadano autenticado desde la tabla CIUDADANOS.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import PyJWTError

from app.core.security import decodificar_token
from app.db.connection import get_db_cursor

# Extrae el token del encabezado "Authorization: Bearer <token>"
bearer_scheme = HTTPBearer(auto_error=False)


def get_ciudadano_actual(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    """
    Valida el JWT enviado por la PWA y verifica en base de datos que el ciudadano
    exista y siga activo. Se usará en todos los endpoints privados del ciudadano.
    """
    credenciales_invalidas = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido o expirado.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None or not credentials.credentials:
        raise credenciales_invalidas

    try:
        payload = decodificar_token(credentials.credentials)
        # Verificamos que el token pertenezca explícitamente a un ciudadano
        if payload.get("tipo") != "ciudadano":
            raise credenciales_invalidas

        id_ciudadano = payload.get("sub")
        if id_ciudadano is None:
            raise credenciales_invalidas
    except PyJWTError:
        raise credenciales_invalidas

    # Consultamos a CIUDADANOS (nunca a USUARIOS, que es solo para personal municipal)
    with get_db_cursor(autocommit=True) as (_, cur):
        cur.execute(
            """
            SELECT id_ciudadano, dni, nombres, apellidos, correo, celular, activo
            FROM dbo.CIUDADANOS
            WHERE id_ciudadano = ?
            """,
            (int(id_ciudadano),),
        )
        fila = cur.fetchone()

    if not fila:
        raise credenciales_invalidas

    if not bool(fila.activo):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="La cuenta ciudadana se encuentra inactiva.",
        )

    return {
        "id_ciudadano": fila.id_ciudadano,
        "dni": fila.dni,
        "nombres": fila.nombres,
        "apellidos": fila.apellidos,
        "correo": fila.correo,
        "celular": fila.celular,
        "activo": bool(fila.activo),
    }