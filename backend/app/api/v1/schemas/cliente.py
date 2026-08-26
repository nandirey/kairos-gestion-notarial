from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, Dict, Any
from datetime import datetime
import uuid

class ClienteBase(BaseModel):
    tipo_persona: str = Field(..., description="fisica o juridica")
    tipo_documento: str = Field(..., description="DNI, CUIT, CUIL, PASAPORTE")
    numero_documento: str = Field(..., description="Número sin puntos ni guiones")
    
    # Física
    nombre: str = Field(..., min_length=2)
    apellido: str = Field(..., min_length=2)
    
    # Jurídica
    razon_social: Optional[str] = None
    
    # Contacto
    email: Optional[EmailStr] = None
    telefono: Optional[str] = None
    telefono_alternativo: Optional[str] = None
    
    # Dirección
    direccion: Optional[str] = None
    localidad: Optional[str] = None
    departamento: Optional[str] = None
    codigo_postal: Optional[str] = None
    pais: str = "Argentina"
    
    # Notarial
    fecha_nacimiento: Optional[datetime] = None
    nacionalidad: Optional[str] = None
    estado_civil: Optional[str] = None
    profesion: Optional[str] = None
    
    # Bancario
    banco: Optional[str] = None
    cbu: Optional[str] = Field(None, min_length=22, max_length=22)
    
    metadata_cliente: Optional[Dict[str, Any]] = {}

    @field_validator('numero_documento')
    def validar_documento(cls, v):
        # Eliminar caracteres no numéricos
        import re
        v_clean = re.sub(r'[^0-9]', '', v)
        if len(v_clean) < 7:
            raise ValueError('El documento debe tener al menos 7 números')
        return v_clean

class ClienteCreate(ClienteBase):
    pass

class ClienteUpdate(BaseModel):
    # Todo opcional para PATCH
    email: Optional[EmailStr] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    estado_civil: Optional[str] = None
    profesion: Optional[str] = None
    activo: Optional[bool] = None

class ClienteResponse(ClienteBase):
    id_cliente: uuid.UUID
    activo: bool
    fecha_creacion: datetime
    fecha_actualizacion: Optional[datetime] = None
    id_usuario_creador: uuid.UUID
    
    class Config:
        from_attributes = True
