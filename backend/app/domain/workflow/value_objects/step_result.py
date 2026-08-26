from pydantic import BaseModel
from enum import Enum
from typing import Optional

class StepStatus(str, Enum):
    COMPLETED = "completed"
    WAITING = "waiting"
    FAILED = "failed"

class StepResult(BaseModel):
    status: StepStatus
    next_step_id: Optional[str] = None
    reason: Optional[str] = None
    error: Optional[str] = None
