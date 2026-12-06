"""
auth.py (router)
Endpoints de autenticación ciudadana para SIGEIU Web Móvil:
- POST /api/v1/auth/register: registra un ciudadano en dbo.CIUDADANOS.
- POST /api/v1/auth/login: autentica por DNI o correo y devuelve un JWT.
"""

from fastapi import APIRouter, HTTPException, status
import pyodbc

from app.core.security import crear_token_acceso, generar_hash, verificar_clave
from app.db.connection import get_db_cursor
from app.schemas.auth import (
    CiudadanoLoginRequest,
    CiudadanoPublicoResponse,
    CiudadanoRegistroRequest,
    TokenResponse,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Autenticación Ciudadana"])


@router.post(
    "/register",
    response_model=CiudadanoPublicoResponse,
    status_code=status.HTTP_201_CREATED,
)
def registrar_ciudadano(datos: CiudadanoRegistroRequest):
    """
    Registra un nuevo ciudadano en la tabla CIUDADANOS.
    No inserta en USUARIOS ni altera ROLES para mantener separado el backoffice de escritorio.
    """
    correo_normalizado = datos.correo.strip().lower()

    # Genera el hash PBKDF2 con el mismo formato que usa el sistema de escritorio
    try:
        clave_hash = generar_hash(datos.password)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    with get_db_cursor(autocommit=False) as (_, cur):
        # Comprueba si ya existe un ciudadano con ese DNI o correo
        cur.execute(
            """
            SELECT id_ciudadano
            FROM dbo.CIUDADANOS
            WHERE dni = ? OR LOWER(correo) = ?
            """,
            (datos.dni, correo_normalizado),
        )
        existente = cur.fetchone()
        if existente:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe un ciudadano registrado con ese DNI o correo.",
            )

        try:
            cur.execute(
                """
                INSERT INTO dbo.CIUDADANOS (
                    dni, nombres, apellidos, correo, celular, clave_hash, activo
                )
                OUTPUT
                    INSERTED.id_ciudadano,
                    INSERTED.dni,
                    INSERTED.nombres,
                    INSERTED.apellidos,
                    INSERTED.correo,
                    INSERTED.celular,
                    INSERTED.activo
                VALUES (?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    datos.dni,
                    datos.nombres,
                    datos.apellidos,
                    correo_normalizado,
                    datos.celular,
                    clave_hash,
                ),
            )
            creado = cur.fetchone()
        except pyodbc.IntegrityError:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El DNI o correo ya se encuentra registrado.",
            )

    return CiudadanoPublicoResponse(
        id_ciudadano=creado.id_ciudadano,
        dni=creado.dni,
        nombres=creado.nombres,
        apellidos=creado.apellidos,
        correo=creado.correo,
        celular=creado.celular,
        activo=bool(creado.activo),
    )


@router.post("/login", response_model=TokenResponse)
def login_ciudadano(credenciales: CiudadanoLoginRequest):
    """
    Inicia sesión para un ciudadano usando su DNI (8 dígitos) o su correo electrónico.
    Devuelve un token JWT para consumir los endpoints protegidos de la PWA.
    """
    identificador = credenciales.identifier

    with get_db_cursor(autocommit=True) as (_, cur):
        # Busca por DNI exacto o por correo en minúsculas dentro de CIUDADANOS
        cur.execute(
            """
            SELECT
                id_ciudadano, dni, nombres, apellidos, correo, celular, clave_hash, activo
            FROM dbo.CIUDADANOS
            WHERE dni = ? OR LOWER(correo) = ?
            """,
            (identificador, identificador),
        )
        fila = cur.fetchone()

    # Usamos un mensaje genérico para no revelar si existe o no el DNI/correo
    if not fila or not verificar_clave(credenciales.password, fila.clave_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not bool(fila.activo):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="La cuenta ciudadana está inactiva.",
        )

    token = crear_token_acceso(
        {
            "sub": str(fila.id_ciudadano),
            "dni": fila.dni,
            "tipo": "ciudadano",
        }
    )

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        ciudadano=CiudadanoPublicoResponse(
            id_ciudadano=fila.id_ciudadano,
            dni=fila.dni,
            nombres=fila.nombres,
            apellidos=fila.apellidos,
            correo=fila.correo,
            celular=fila.celular,
            activo=bool(fila.activo),
        ),
    )