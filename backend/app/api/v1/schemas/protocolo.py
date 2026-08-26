from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from uuid import UUID
from datetime import datetime

class PasoProtocolo(BaseModel):
    orden: int = Field(..., description="Número de orden en el workflow (1, 2, 3...)")
    nombre: str = Field(..., description="Nombre del paso")
    descripcion: Optional[str] = None
    icono: Optional[str] = None
    color: Optional[str] = None
    tareas: Optional[List[str]] = Field(default_factory=list)
    documentos_requeridos: Optional[List[str]] = Field(default_factory=list)
    es_final: Optional[bool] = False
    siguiente: Optional[Dict[str, Any]] = None

class ProtocoloBase(BaseModel):
    nombre: str
    descripcion: Optional[str] = None
    pasos: List[Dict[str, Any]] = Field(default_factory=list)
    configuracion: Optional[Dict[str, Any]] = Field(default_factory=dict)

class ProtocoloCreate(ProtocoloBase):
    id_arancel: UUID
    notas_version: Optional[str] = "Versión inicial"

class ProtocoloUpdate(BaseModel):
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    pasos: Optional[List[Dict[str, Any]]] = None
    configuracion: Optional[Dict[str, Any]] = None
    notas_version: Optional[str] = None

class ProtocoloResponse(ProtocoloBase):
    id_protocolo: UUID
    id_arancel: UUID
    version: int
    activo: bool
    es_ultima_version: bool
    notas_version: Optional[str] = None
    fecha_creacion: datetime
    fecha_actualizacion: Optional[datetime] = None
    id_usuario_creador: UUID

    class Config:
        from_attributes = True
