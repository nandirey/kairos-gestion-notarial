from pydantic import BaseModel, EmailStr, Field, UUID4
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID

class ProfesionalBase(BaseModel):
    matricula: str
    especialidad: str = "general"
    años_experiencia: Optional[int] = None
    ruc: Optional[str] = None
    telefono_profesional: Optional[str] = None
    email_profesional: Optional[EmailStr] = None
    direccion_profesional: Optional[str] = None
    estudio_nombre: Optional[str] = None
    estudio_direccion: Optional[str] = None
    estudio_telefono: Optional[str] = None
    estudio_email: Optional[EmailStr] = None
    carga_maxima: int = 15
    estado: str = "activo"
    notificaciones: Dict[str, bool] = {"email": True, "sms": False, "push": True}
    horario: Dict[str, Any] = {
        "lunes": {"inicio": "09:00", "fin": "18:00"},
        "martes": {"inicio": "09:00", "fin": "18:00"},
        "miercoles": {"inicio": "09:00", "fin": "18:00"},
        "jueves": {"inicio": "09:00", "fin": "18:00"},
        "viernes": {"inicio": "09:00", "fin": "18:00"},
        "sabado": {"inicio": None, "fin": None},
        "domingo": {"inicio": None, "fin": None}
    }

class ProfesionalCreate(ProfesionalBase):
    id_usuario: UUID

class ProfesionalUpdate(BaseModel):
    matricula: Optional[str] = None
    especialidad: Optional[str] = None
    años_experiencia: Optional[int] = None
    ruc: Optional[str] = None
    telefono_profesional: Optional[str] = None
    email_profesional: Optional[EmailStr] = None
    direccion_profesional: Optional[str] = None
    estudio_nombre: Optional[str] = None
    estudio_direccion: Optional[str] = None
    estudio_telefono: Optional[str] = None
    estudio_email: Optional[EmailStr] = None
    carga_maxima: Optional[int] = None
    estado: Optional[str] = None
    notificaciones: Optional[Dict[str, bool]] = None
    horario: Optional[Dict[str, Any]] = None

class UsuarioBaseResponse(BaseModel):
    id_usuario: UUID
    nombre: str
    apellido: Optional[str] = ""
    email: str
    
    class Config:
        from_attributes = True

class ProfesionalResponse(ProfesionalBase):
    id_profesional: UUID
    id_usuario: UUID
    usuario: Optional[UsuarioBaseResponse] = None
    
    class Config:
        from_attributes = True

class ProfesionalListResponse(BaseModel):
    items: List[ProfesionalResponse]
    total: int
    limit: int
    offset: int

class CargaTrabajoResponse(BaseModel):
    profesional_id: UUID
    expedientes_activos: int
    carga_maxima: int
    disponible: int
    porcentaje_carga: float
