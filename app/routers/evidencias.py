"""
routers/evidencias.py
Endpoints para subir y consultar evidencias fotográficas de incidencias ciudadanas.
"""

import logging
from pathlib import Path as FilePath
import sys
import traceback
import uuid
import pyodbc
from fastapi import APIRouter, Depends, File, Form, HTTPException, Path, UploadFile, status

from app.core.config import settings
from app.core.deps import get_ciudadano_actual
from app.db.connection import get_db_cursor
from app.schemas.evidencias import EvidenciaOut, EvidenciaSubidaOut

logger = logging.getLogger("sigeiu.evidencias")
router = APIRouter(prefix="/api/v1/incidencias", tags=["Evidencias Ciudadanas"])

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB

TIPOS_PERMITIDOS: dict[str, str] = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def _verificar_incidencia_ciudadano(id_incidencia: int, id_ciudadano: int) -> None:
    """Verifica que la incidencia exista y pertenezca al ciudadano autenticado."""
    with get_db_cursor(autocommit=True) as (_, cur):
        cur.execute(
            """
            SELECT id_incidencia
            FROM dbo.INCIDENCIAS
            WHERE id_incidencia = ? AND id_ciudadano = ?
            """,
            (id_incidencia, id_ciudadano),
        )
        fila = cur.fetchone()

    if not fila:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incidencia no encontrada o no pertenece al ciudadano autenticado.",
        )


@router.post(
    "/{id_incidencia}/evidencias",
    response_model=EvidenciaSubidaOut,
    status_code=status.HTTP_201_CREATED,
)
async def subir_evidencia_incidencia(
    id_incidencia: int = Path(..., gt=0),
    archivo: UploadFile = File(...),
    descripcion: str | None = Form(default=None, max_length=300),
    ciudadano: dict = Depends(get_ciudadano_actual),
):
    """Sube una evidencia de imagen para una incidencia del ciudadano autenticado."""
    id_ciudadano = int(ciudadano["id_ciudadano"])
    _verificar_incidencia_ciudadano(id_incidencia, id_ciudadano)

    content_type = (archivo.content_type or "").lower().strip()
    if content_type not in TIPOS_PERMITIDOS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Formato de archivo no permitido. Usa JPG, PNG o WEBP.",
        )

    contenido = await archivo.read()
    if not contenido:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo enviado está vacío.",
        )

    if len(contenido) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="La imagen supera el límite máximo permitido de 5 MB.",
        )

    extension = TIPOS_PERMITIDOS[content_type]
    nombre_seguro = f"{uuid.uuid4().hex}{extension}"
    carpeta_incidencia = settings.UPLOADS_DIR / "evidencias" / str(id_incidencia)
    carpeta_incidencia.mkdir(parents=True, exist_ok=True)
    ruta_fisica = carpeta_incidencia / nombre_seguro

    try:
        ruta_fisica.write_bytes(contenido)
        ruta_relativa = f"uploads/evidencias/{id_incidencia}/{nombre_seguro}"
        nombre_original = FilePath(archivo.filename or nombre_seguro).name[:200]
        desc_limpia = descripcion.strip() if descripcion and descripcion.strip() else None

        with get_db_cursor(autocommit=False) as (_, cur):
            cur.execute(
                """
                INSERT INTO dbo.EVIDENCIAS (
                    id_incidencia,
                    id_usuario,
                    id_ciudadano,
                    nombre_archivo,
                    ruta_archivo,
                    tipo_archivo,
                    descripcion,
                    fecha_subida
                )
                OUTPUT
                    INSERTED.id_evidencia,
                    INSERTED.id_incidencia,
                    INSERTED.nombre_archivo,
                    INSERTED.ruta_archivo,
                    INSERTED.tipo_archivo,
                    INSERTED.descripcion,
                    INSERTED.fecha_subida
                VALUES (?, NULL, ?, ?, ?, ?, ?, GETDATE())
                """,
                (
                    id_incidencia,
                    id_ciudadano,
                    nombre_original,
                    ruta_relativa,
                    content_type,
                    desc_limpia,
                ),
            )
            fila = cur.fetchone()
    except pyodbc.Error as exc:
        logger.exception(
            "Error SQL al registrar evidencia (id_incidencia=%s, id_ciudadano=%s, ruta=%s): %s",
            id_incidencia,
            id_ciudadano,
            ruta_fisica,
            exc,
        )
        traceback.print_exc(file=sys.stderr)
        if ruta_fisica.exists():
            ruta_fisica.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo registrar la evidencia en la base de datos.",
        )
    except Exception as exc:
        logger.exception(
            "Error inesperado al guardar evidencia (id_incidencia=%s, ruta=%s): %s",
            id_incidencia,
            ruta_fisica,
            exc,
        )
        traceback.print_exc(file=sys.stderr)
        if ruta_fisica.exists():
            ruta_fisica.unlink(missing_ok=True)
        raise

    evidencia_creada = EvidenciaOut(
        id_evidencia=int(fila.id_evidencia),
        id_incidencia=int(fila.id_incidencia),
        nombre_archivo=fila.nombre_archivo,
        ruta_archivo=fila.ruta_archivo,
        tipo_archivo=fila.tipo_archivo,
        descripcion=fila.descripcion,
        fecha_subida=fila.fecha_subida,
    )

    return EvidenciaSubidaOut(
        evidencia=evidencia_creada,
        mensaje="Evidencia subida correctamente.",
    )


@router.get("/{id_incidencia}/evidencias", response_model=list[EvidenciaOut])
def listar_evidencias_incidencia(
    id_incidencia: int = Path(..., gt=0),
    ciudadano: dict = Depends(get_ciudadano_actual),
):
    """Lista las evidencias asociadas a una incidencia del ciudadano autenticado."""
    id_ciudadano = int(ciudadano["id_ciudadano"])
    _verificar_incidencia_ciudadano(id_incidencia, id_ciudadano)

    with get_db_cursor(autocommit=True) as (_, cur):
        cur.execute(
            """
            SELECT
                id_evidencia,
                id_incidencia,
                nombre_archivo,
                ruta_archivo,
                tipo_archivo,
                descripcion,
                fecha_subida
            FROM dbo.EVIDENCIAS
            WHERE id_incidencia = ?
            ORDER BY fecha_subida DESC, id_evidencia DESC
            """,
            (id_incidencia,),
        )
        filas = cur.fetchall()

    return [
        EvidenciaOut(
            id_evidencia=int(f.id_evidencia),
            id_incidencia=int(f.id_incidencia),
            nombre_archivo=f.nombre_archivo,
            ruta_archivo=f.ruta_archivo,
            tipo_archivo=f.tipo_archivo,
            descripcion=f.descripcion,
            fecha_subida=f.fecha_subida,
        )
        for f in filas
    ]