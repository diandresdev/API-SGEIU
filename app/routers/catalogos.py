"""
routers/catalogos.py
Endpoints de consulta de catálogos públicos/PWA para SIGEIU.
"""

from fastapi import APIRouter
from app.db.connection import get_db_cursor
from app.schemas.incidencias import CategoriaOut

router = APIRouter(prefix="/api/v1/catalogos", tags=["Catálogos"])


@router.get("/categorias", response_model=list[CategoriaOut])
def listar_categorias_activas():
    """Devuelve las categorías activas registradas en dbo.CATEGORIAS."""
    with get_db_cursor(autocommit=True) as (_, cur):
        cur.execute(
            """
            SELECT id_categoria, nombre_categoria, descripcion, id_area
            FROM dbo.CATEGORIAS
            WHERE activo = 1
            ORDER BY nombre_categoria ASC
            """
        )
        filas = cur.fetchall()

    return [
        CategoriaOut(
            id_categoria=fila.id_categoria,
            nombre_categoria=fila.nombre_categoria,
            descripcion=fila.descripcion,
            id_area=fila.id_area,
        )
        for fila in filas
    ]