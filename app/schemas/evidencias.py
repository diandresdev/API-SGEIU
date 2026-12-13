"""
schemas/evidencias.py
Modelos Pydantic para registro y consulta de evidencias en incidencias ciudadanas.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class EvidenciaOut(BaseModel):
    id_evidencia: int
    id_incidencia: int
    nombre_archivo: str
    ruta_archivo: str
    tipo_archivo: Optional[str] = None
    descripcion: Optional[str] = None
    fecha_subida: Optional[datetime] = None


class EvidenciaSubidaOut(BaseModel):
    evidencia: EvidenciaOut
    mensaje: str