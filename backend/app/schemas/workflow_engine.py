from pydantic import BaseModel, UUID4
from typing import Dict, Any, Optional

class StartWorkflowRequest(BaseModel):
    compiled_workflow_id: UUID4
    expediente_id: Optional[UUID4] = None
    initial_variables: Optional[Dict[str, Any]] = None

class CompleteStepRequest(BaseModel):
    variables: Optional[Dict[str, Any]] = None

class WorkflowInstanceResponse(BaseModel):
    id: UUID4
    status: str
    current_step_id: Optional[str] = None
    variables: Dict[str, Any]
    started_at: str
    completed_at: Optional[str] = None
