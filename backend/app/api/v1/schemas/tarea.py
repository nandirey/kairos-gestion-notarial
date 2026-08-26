from pydantic import BaseModel, Field, field_validator, ConfigDict
from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import UUID
from enum import Enum

class EstadoTarea(str, Enum):
    PENDIENTE = "Pendiente"
    EN_PROGRESO = "En_Progreso"
    COMPLETADA = "Completada"
    BLOQUEADA = "Bloqueada"
    CANCELADA = "Cancelada"

class PrioridadTarea(str, Enum):
    BAJA = "Baja"
    MEDIA = "Media"
    ALTA = "Alta"
    URGENTE = "Urgente"

class TareaCreate(BaseModel):
    titulo: str = Field(..., max_length=200)
    descripcion: str = Field(..., max_length=500)
    id_estado: UUID
    id_responsable: Optional[UUID] = None
    tipo_tarea: str = "general"
    prioridad: PrioridadTarea = PrioridadTarea.MEDIA
    fecha_limite: Optional[datetime] = None
    orden: int = 0
    grupo: Optional[str] = None
    es_automatica: bool = False
    requiere_aprobacion: bool = False
    dependencias: Optional[List[UUID]] = None
    metadata_tarea: Optional[Dict[str, Any]] = None
    
    @field_validator('fecha_limite')
    @classmethod
    def validar_fecha_limite(cls, v):
        if v and v < datetime.utcnow():
            raise ValueError("La fecha límite no puede ser en el pasado")
        return v

class TareaUpdate(BaseModel):
    titulo: Optional[str] = Field(None, max_length=200)
    descripcion: Optional[str] = Field(None, max_length=500)
    id_responsable: Optional[UUID] = None
    prioridad: Optional[PrioridadTarea] = None
    fecha_limite: Optional[datetime] = None
    estado_tarea: Optional[EstadoTarea] = None
    metadata_tarea: Optional[Dict[str, Any]] = None

class TareaResponse(BaseModel):
    id_tarea: UUID
    id_expediente: UUID
    id_estado: UUID
    titulo: str
    descripcion: str
    tipo_tarea: str
    estado_tarea: EstadoTarea
    prioridad: PrioridadTarea
    fecha_creacion: datetime
    fecha_limite: Optional[datetime]
    fecha_inicio: Optional[datetime]
    fecha_completada: Optional[datetime]
    id_responsable: Optional[UUID]
    id_creador: Optional[UUID]
    orden: int
    grupo: Optional[str]
    es_automatica: bool
    requiere_aprobacion: bool
    dependencias: Optional[List[UUID]]
    metadata_tarea: Optional[Dict[str, Any]]
    
    expediente: Optional[Dict[str, Any]] = None
    responsable: Optional[Dict[str, Any]] = None
    
    model_config = ConfigDict(from_attributes=True)

class TareaListResponse(BaseModel):
    items: List[TareaResponse]
    total: int
    page: int
    limit: int
