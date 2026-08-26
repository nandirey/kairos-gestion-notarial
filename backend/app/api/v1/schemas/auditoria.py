from pydantic import BaseModel, ConfigDict
from typing import Optional, Dict, Any
from uuid import UUID
from datetime import datetime

class AuditoriaResponse(BaseModel):
    id_auditoria: UUID
    id_usuario: Optional[UUID] = None
    accion: str
    contexto: Optional[Dict[str, Any]] = None
    fecha: datetime

    model_config = ConfigDict(from_attributes=True)

class EventoResponse(BaseModel):
    id_evento: UUID
    id_expediente: UUID
    id_actor: Optional[UUID] = None
    tipo_evento: str
    payload: Optional[Dict[str, Any]] = None
    fecha_hora: datetime

    model_config = ConfigDict(from_attributes=True)
