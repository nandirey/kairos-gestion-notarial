from typing import Optional, Dict, Any
from uuid import UUID
from pydantic import BaseModel, EmailStr, ConfigDict
from datetime import datetime

class PreferenciasNotificacion(BaseModel):
    email: bool = True
    push: bool = True
    eventos: Optional[Dict[str, bool]] = None

class UsuarioBase(BaseModel):
    nombre: str
    apellido: Optional[str] = None
    email: EmailStr
    rol: Optional[str] = "EMPLEADO"
    permisos: Optional[Dict[str, Any]] = None
    activo: Optional[bool] = True
    verificado: Optional[bool] = False
    telefono: Optional[str] = None
    cargo: Optional[str] = None
    especialidad: Optional[str] = None
    foto_perfil: Optional[str] = None

class UsuarioCreate(UsuarioBase):
    password: str

class UsuarioUpdate(BaseModel):
    nombre: Optional[str] = None
    apellido: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    rol: Optional[str] = None
    permisos: Optional[Dict[str, Any]] = None
    activo: Optional[bool] = None
    verificado: Optional[bool] = None
    telefono: Optional[str] = None
    cargo: Optional[str] = None
    especialidad: Optional[str] = None
    foto_perfil: Optional[str] = None
    preferencias_notificacion: Optional[PreferenciasNotificacion] = None

class UsuarioResponse(UsuarioBase):
    id_usuario: UUID
    fecha_creacion: datetime
    fecha_ultimo_acceso: Optional[datetime] = None
    preferencias_notificacion: Optional[PreferenciasNotificacion] = None
    
    model_config = ConfigDict(from_attributes=True)

class Token(BaseModel):
    access_token: str
    token_type: str

class LoginData(BaseModel):
    email: EmailStr
    password: str
