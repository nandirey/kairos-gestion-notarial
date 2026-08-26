from pydantic import BaseModel, UUID4
from typing import Dict, Any, Optional

class WorkflowActor(BaseModel):
    user_id: UUID4
    role: str
    name: Optional[str] = None

class WorkflowStep(BaseModel):
    id: str
    nombre: str
    descripcion: Optional[str] = None
    tipo: str  # human, auto, decision, form
    configuracion: Dict[str, Any] = {}
    siguiente: Optional[list] = None

class WorkflowContext(BaseModel):
    instance_id: UUID4
    execution_id: UUID4
    expediente_id: Optional[UUID4] = None
    variables: Dict[str, Any]
    current_step: WorkflowStep
    actor: Optional[WorkflowActor] = None
    action: str = "execute"
