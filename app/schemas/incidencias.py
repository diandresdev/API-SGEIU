"""
schemas/incidencias.py
Modelos Pydantic para catálogos, creación de incidencias ciudadanas y seguimiento.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class CategoriaOut(BaseModel):
    id_categoria: int
    nombre_categoria: str
    descripcion: Optional[str] = None
    id_area: Optional[int] = None


class IncidenciaCreate(BaseModel):
    titulo: str = Field(..., min_length=3, max_length=150)
    descripcion: str = Field(..., min_length=5, max_length=1000)
    ubicacion: str = Field(..., min_length=3, max_length=250)
    referencia: Optional[str] = Field(default=None, max_length=250)
    id_categoria: int = Field(..., gt=0)
    latitud: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitud: Optional[float] = Field(default=None, ge=-180.0, le=180.0)


class IncidenciaCreadaOut(BaseModel):
    id_incidencia: int
    codigo: str
    titulo: str
    estado: str
    prioridad: str
    origen: str
    mensaje: str


class IncidenciaResumenOut(BaseModel):
    id_incidencia: int
    codigo: str
    titulo: str
    descripcion: str
    ubicacion: str
    referencia: Optional[str] = None
    id_categoria: int
    nombre_categoria: str
    id_area_responsable: Optional[int] = None
    nombre_area: Optional[str] = None
    id_prioridad: int
    nombre_prioridad: str
    id_estado: int
    nombre_estado: str
    origen: str
    latitud: Optional[float] = None
    longitud: Optional[float] = None
    fecha_reporte: Optional[datetime] = None
    fecha_actualizacion: Optional[datetime] = None


class EventoTimelineOut(BaseModel):
    id_historial: int
    tipo_cambio: Optional[str] = None
    estado_anterior: Optional[str] = None
    estado_nuevo: str
    fecha_cambio: Optional[datetime] = None
    detalle: Optional[str] = None


class IncidenciaTimelineOut(BaseModel):
    id_incidencia: int
    codigo: str
    titulo: str
    estado_actual: str
    fecha_reporte: Optional[datetime] = None
    fecha_actualizacion: Optional[datetime] = None
    eventos: list[EventoTimelineOut]