from pydantic import BaseModel
from typing import Dict, Any, Optional
import uuid

from app.domain.workflow.entities.workflow_definition import WorkflowStep

class WorkflowActor(BaseModel):
    user_id: uuid.UUID
    role: str

class WorkflowContext(BaseModel):
    instance_id: uuid.UUID
    execution_id: uuid.UUID
    expediente_id: Optional[uuid.UUID] = None
    
    variables: Dict[str, Any]
    current_step: WorkflowStep
    
    actor: Optional[WorkflowActor] = None
