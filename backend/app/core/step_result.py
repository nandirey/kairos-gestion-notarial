from enum import Enum
from pydantic import BaseModel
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
    
    def is_completed(self) -> bool:
        return self.status == StepStatus.COMPLETED
    
    def is_waiting(self) -> bool:
        return self.status == StepStatus.WAITING
    
    def is_failed(self) -> bool:
        return self.status == StepStatus.FAILED
