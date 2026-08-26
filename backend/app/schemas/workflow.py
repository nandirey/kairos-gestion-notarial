from pydantic import BaseModel, Field, validator, UUID4
from typing import List, Dict, Any, Optional
from enum import Enum
from datetime import datetime

class StepType(str, Enum):
    HUMAN = "human"
    AUTO = "auto"
    DECISION = "decision"
    FORM = "form"
    PARALLEL = "parallel"

class WorkflowStep(BaseModel):
    id: str = Field(..., min_length=1, max_length=50)
    nombre: str = Field(..., min_length=1, max_length=100)
    descripcion: Optional[str] = Field(None, max_length=500)
    tipo: StepType
    configuracion: Dict[str, Any] = Field(default_factory=dict)
    siguiente: Optional[List[str]] = Field(default_factory=list)
    
    @validator('id')
    def validate_id(cls, v):
        if not v.isalnum() and '_' not in v:
            raise ValueError("ID must be alphanumeric or contain underscores")
        return v

class WorkflowDefinitionBase(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100)
    descripcion: Optional[str] = None
    pasos: List[WorkflowStep] = Field(..., min_items=1)
    
    @validator('pasos')
    def validate_pasos(cls, pasos):
        # Validar IDs únicos
        ids = [p.id for p in pasos]
        if len(ids) != len(set(ids)):
            raise ValueError("Step IDs must be unique")
        
        # Validar referencias
        for paso in pasos:
            if paso.siguiente:
                for next_id in paso.siguiente:
                    if next_id not in ids:
                        raise ValueError(f"Invalid reference to step '{next_id}'")
        
        return pasos

class WorkflowDefinitionCreate(WorkflowDefinitionBase):
    pass

class WorkflowDefinitionUpdate(WorkflowDefinitionBase):
    nombre: Optional[str] = None
    pasos: Optional[List[WorkflowStep]] = None

class WorkflowDefinitionResponse(WorkflowDefinitionBase):
    id: UUID4
    version: int
    activo: bool
    es_ultima_version: bool
    fecha_creacion: datetime
    id_usuario_creador: UUID4
    notas_version: Optional[str] = None
    
    class Config:
        from_attributes = True
