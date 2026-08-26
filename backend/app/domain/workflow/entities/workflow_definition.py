from pydantic import BaseModel
from typing import List, Optional, Any, Dict

class Branch(BaseModel):
    id: str
    condition: str
    next_step_id: str

class WorkflowStep(BaseModel):
    id: str
    type: str  # decision, formulario, documento, paso, regla, automatizacion, notificacion
    nombre: str
    descripcion: Optional[str] = None
    branches: Optional[List[Branch]] = None
    configuracion: Optional[Dict[str, Any]] = None

class WorkflowDefinition(BaseModel):
    schema_version: str
    nombre: str
    descripcion: Optional[str] = None
    pasos: List[WorkflowStep]
