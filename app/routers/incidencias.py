"""
routers/incidencias.py
Endpoints para creación y seguimiento de incidencias ciudadanas (PWA).
"""

from decimal import Decimal, ROUND_HALF_UP
import logging
import sys
import traceback
from fastapi import APIRouter, Depends, HTTPException, Path, status
import pyodbc

from app.core.deps import get_ciudadano_actual
from app.db.connection import get_db_cursor
from app.schemas.incidencias import (
    EventoTimelineOut,
    IncidenciaCreadaOut,
    IncidenciaCreate,
    IncidenciaResumenOut,
    IncidenciaTimelineOut,
)

logger = logging.getLogger("sigeiu.incidencias")
router = APIRouter(prefix="/api/v1/incidencias", tags=["Incidencias Ciudadanas"])


def _to_decimal_coord(value: float | None) -> Decimal | None:
    """Normaliza coordenadas GPS a DECIMAL(10,7) para enlace seguro en pyodbc/SQL Server."""
    if value is None:
        return None
    return Decimal(str(value)).quantize(Decimal("0.0000001"), rounding=ROUND_HALF_UP)


@router.post(
    "",
    response_model=IncidenciaCreadaOut,
    status_code=status.HTTP_201_CREATED,
)
def crear_incidencia_ciudadana(
    payload: IncidenciaCreate,
    ciudadano: dict = Depends(get_ciudadano_actual),
):
    """
    Crea una incidencia reportada por el ciudadano autenticado usando
    el procedimiento almacenado dbo.SP_CREAR_INCIDENCIA_WEB.
    """
    id_ciudadano = int(ciudadano["id_ciudadano"])
    titulo = payload.titulo.strip()
    descripcion = payload.descripcion.strip()
    ubicacion = payload.ubicacion.strip()
    referencia = payload.referencia.strip() if payload.referencia and payload.referencia.strip() else None
    latitud = _to_decimal_coord(payload.latitud)
    longitud = _to_decimal_coord(payload.longitud)

    try:
        with get_db_cursor(autocommit=False) as (_, cur):
            sql_sp = """
                SET NOCOUNT ON;
                DECLARE @o_id_incidencia INT;
                DECLARE @o_codigo VARCHAR(30);

                EXEC dbo.SP_CREAR_INCIDENCIA_WEB
                    @p_id_ciudadano = ?,
                    @p_titulo = ?,
                    @p_descripcion = ?,
                    @p_ubicacion = ?,
                    @p_referencia = ?,
                    @p_id_categoria = ?,
                    @p_latitud = ?,
                    @p_longitud = ?,
                    @o_id_incidencia = @o_id_incidencia OUTPUT,
                    @o_codigo = @o_codigo OUTPUT;

                SELECT @o_id_incidencia AS id_incidencia, @o_codigo AS codigo;
            """
            cur.execute(
                sql_sp,
                (
                    id_ciudadano,
                    titulo,
                    descripcion,
                    ubicacion,
                    referencia,
                    payload.id_categoria,
                    latitud,
                    longitud,
                ),
            )
            while cur.description is None and cur.nextset():
                pass
            resultado = cur.fetchone()
    except pyodbc.Error as exc:
        mensaje_sql = str(exc)
        if "Categoría inválida o inactiva" in mensaje_sql:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La categoría seleccionada no existe o se encuentra inactiva.",
            )
        logger.exception(
            "Error SQL al crear incidencia (id_ciudadano=%s, id_categoria=%s, lat=%s, lng=%s, lens=(%s,%s,%s,%s)): %s",
            id_ciudadano,
            payload.id_categoria,
            latitud,
            longitud,
            len(titulo),
            len(descripcion),
            len(ubicacion),
            len(referencia) if referencia else 0,
            mensaje_sql,
        )
        traceback.print_exc(file=sys.stderr)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo registrar la incidencia en la base de datos.",
        )
    except Exception as exc:
        logger.exception(
            "Error inesperado al crear incidencia (id_ciudadano=%s, id_categoria=%s): %s",
            id_ciudadano,
            payload.id_categoria,
            exc,
        )
        traceback.print_exc(file=sys.stderr)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo registrar la incidencia en la base de datos.",
        )

    if not resultado or resultado.id_incidencia is None:
        logger.error(
            "SP_CREAR_INCIDENCIA_WEB no devolvió id_incidencia (id_ciudadano=%s, id_categoria=%s, resultado=%r)",
            id_ciudadano,
            payload.id_categoria,
            resultado,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se obtuvo confirmación del registro de la incidencia.",
        )

    return IncidenciaCreadaOut(
        id_incidencia=int(resultado.id_incidencia),
        codigo=str(resultado.codigo),
        titulo=titulo,
        estado="Pendiente",
        prioridad="Media",
        origen="Web",
        mensaje="Incidencia registrada correctamente.",
    )


@router.get("/mis-reportes", response_model=list[IncidenciaResumenOut])
def listar_mis_reportes(ciudadano: dict = Depends(get_ciudadano_actual)):
    """Devuelve únicamente las incidencias creadas por el ciudadano autenticado."""
    id_ciudadano = int(ciudadano["id_ciudadano"])

    with get_db_cursor(autocommit=True) as (_, cur):
        cur.execute(
            """
            SELECT
                i.id_incidencia,
                i.codigo,
                i.titulo,
                i.descripcion,
                i.ubicacion,
                i.referencia,
                i.id_categoria,
                c.nombre_categoria,
                i.id_area_responsable,
                a.nombre_area,
                i.id_prioridad,
                p.nombre_prioridad,
                i.id_estado,
                e.nombre_estado,
                i.origen,
                i.latitud,
                i.longitud,
                i.fecha_reporte,
                i.fecha_actualizacion
            FROM dbo.INCIDENCIAS i
            JOIN dbo.CATEGORIAS c ON c.id_categoria = i.id_categoria
            JOIN dbo.PRIORIDADES p ON p.id_prioridad = i.id_prioridad
            JOIN dbo.ESTADOS e ON e.id_estado = i.id_estado
            LEFT JOIN dbo.AREAS a ON a.id_area = i.id_area_responsable
            WHERE i.id_ciudadano = ?
            ORDER BY i.fecha_reporte DESC, i.id_incidencia DESC
            """,
            (id_ciudadano,),
        )
        filas = cur.fetchall()

    return [
        IncidenciaResumenOut(
            id_incidencia=fila.id_incidencia,
            codigo=fila.codigo,
            titulo=fila.titulo,
            descripcion=fila.descripcion,
            ubicacion=fila.ubicacion,
            referencia=fila.referencia,
            id_categoria=fila.id_categoria,
            nombre_categoria=fila.nombre_categoria,
            id_area_responsable=fila.id_area_responsable,
            nombre_area=fila.nombre_area,
            id_prioridad=fila.id_prioridad,
            nombre_prioridad=fila.nombre_prioridad,
            id_estado=fila.id_estado,
            nombre_estado=fila.nombre_estado,
            origen=fila.origen,
            latitud=float(fila.latitud) if fila.latitud is not None else None,
            longitud=float(fila.longitud) if fila.longitud is not None else None,
            fecha_reporte=fila.fecha_reporte,
            fecha_actualizacion=fila.fecha_actualizacion,
        )
        for fila in filas
    ]


@router.get("/{id_incidencia}/timeline", response_model=IncidenciaTimelineOut)
def obtener_timeline_incidencia(
    id_incidencia: int = Path(..., gt=0),
    ciudadano: dict = Depends(get_ciudadano_actual),
):
    """
    Devuelve el estado actual y el historial cronológico de una incidencia
    perteneciente al ciudadano autenticado (sin exponer comentarios internos).
    """
    id_ciudadano = int(ciudadano["id_ciudadano"])

    with get_db_cursor(autocommit=True) as (_, cur):
        cur.execute(
            """
            SELECT
                i.id_incidencia,
                i.codigo,
                i.titulo,
                e.nombre_estado AS estado_actual,
                i.fecha_reporte,
                i.fecha_actualizacion
            FROM dbo.INCIDENCIAS i
            JOIN dbo.ESTADOS e ON e.id_estado = i.id_estado
            WHERE i.id_incidencia = ? AND i.id_ciudadano = ?
            """,
            (id_incidencia, id_ciudadano),
        )
        incidencia = cur.fetchone()

        if not incidencia:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Incidencia no encontrada o no pertenece al ciudadano autenticado.",
            )

        cur.execute(
            """
            SELECT
                h.id_historial,
                h.tipo_cambio,
                ea.nombre_estado AS estado_anterior,
                en.nombre_estado AS estado_nuevo,
                h.fecha_cambio,
                h.detalle
            FROM dbo.HISTORIAL_INCIDENCIAS h
            LEFT JOIN dbo.ESTADOS ea ON ea.id_estado = h.id_estado_anterior
            JOIN dbo.ESTADOS en ON en.id_estado = h.id_estado_nuevo
            WHERE h.id_incidencia = ?
            ORDER BY h.fecha_cambio ASC, h.id_historial ASC
            """,
            (id_incidencia,),
        )
        filas_hist = cur.fetchall()

    eventos = [
        EventoTimelineOut(
            id_historial=ev.id_historial,
            tipo_cambio=ev.tipo_cambio,
            estado_anterior=ev.estado_anterior,
            estado_nuevo=ev.estado_nuevo,
            fecha_cambio=ev.fecha_cambio,
            detalle=ev.detalle,
        )
        for ev in filas_hist
    ]

    return IncidenciaTimelineOut(
        id_incidencia=incidencia.id_incidencia,
        codigo=incidencia.codigo,
        titulo=incidencia.titulo,
        estado_actual=incidencia.estado_actual,
        fecha_reporte=incidencia.fecha_reporte,
        fecha_actualizacion=incidencia.fecha_actualizacion,
        eventos=eventos,
    )