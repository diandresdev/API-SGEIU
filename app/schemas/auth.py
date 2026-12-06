"""
auth.py (schemas)
Define los esquemas de entrada y salida (Pydantic) para registro, inicio de sesión
y datos públicos de un ciudadano en SIGEIU Web Móvil.
"""

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class CiudadanoRegistroRequest(BaseModel):
    """Datos requeridos para registrar un nuevo ciudadano desde la PWA."""

    # El DNI peruano tiene exactamente 8 dígitos numéricos
    dni: str = Field(..., min_length=8, max_length=8, examples=["12345678"])
    nombres: str = Field(..., min_length=2, max_length=100, examples=["Ana María"])
    apellidos: str = Field(..., min_length=2, max_length=100, examples=["Quispe Soto"])
    correo: EmailStr = Field(..., max_length=120, examples=["ana.quispe@ejemplo.com"])
    celular: str | None = Field(default=None, max_length=15, examples=["987654321"])
    password: str = Field(..., min_length=8, max_length=128, examples=["ClaveSegura123"])

    @field_validator("dni")
    @classmethod
    def validar_dni_numerico(cls, valor: str) -> str:
        """Garantiza que el DNI contenga únicamente 8 dígitos sin espacios ni letras."""
        limpio = valor.strip()
        if not (limpio.isdigit() and len(limpio) == 8):
            raise ValueError("El DNI debe tener exactamente 8 dígitos numéricos.")
        return limpio

    @field_validator("nombres", "apellidos")
    @classmethod
    def limpiar_textos_nombre(cls, valor: str) -> str:
        """Elimina espacios sobrantes al inicio o final y valida longitud mínima."""
        limpio = " ".join(valor.strip().split())
        if len(limpio) < 2:
            raise ValueError("El campo debe tener al menos 2 caracteres.")
        return limpio

    @field_validator("celular")
    @classmethod
    def validar_celular(cls, valor: str | None) -> str | None:
        """Si se envía celular, limpia espacios y verifica que sea numérico."""
        if valor is None:
            return None
        limpio = valor.strip()
        if not limpio:
            return None
        if not limpio.isdigit() or len(limpio) < 6:
            raise ValueError("El celular debe contener solo dígitos válidos.")
        return limpio


class CiudadanoLoginRequest(BaseModel):
    """Credenciales de acceso: puede ingresar con su DNI (8 dígitos) o con su correo."""

    identifier: str = Field(..., min_length=3, max_length=120, examples=["12345678"])
    password: str = Field(..., min_length=1, examples=["ClaveSegura123"])

    @field_validator("identifier")
    @classmethod
    def normalizar_identifier(cls, valor: str) -> str:
        """Normaliza el identificador (minúsculas y sin espacios)."""
        return valor.strip().lower()


class CiudadanoPublicoResponse(BaseModel):
    """Datos públicos del ciudadano (nunca expone clave_hash)."""

    model_config = ConfigDict(from_attributes=True)

    id_ciudadano: int
    dni: str
    nombres: str
    apellidos: str
    correo: str
    celular: str | None = None
    activo: bool


class TokenResponse(BaseModel):
    """Respuesta estándar al iniciar sesión correctamente."""

    access_token: str
    token_type: str = "bearer"
    ciudadano: CiudadanoPublicoResponse