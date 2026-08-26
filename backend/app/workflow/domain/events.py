import hashlib
import json
from enum import Enum
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field

class WorkflowEventType(str, Enum):
    WORKFLOW_STARTED = "WORKFLOW_STARTED"
    NODE_READY = "NODE_READY"
    NODE_STARTED = "NODE_STARTED"
    NODE_COMPLETED = "NODE_COMPLETED"
    NEXT_NODE_RESOLVED = "NEXT_NODE_RESOLVED"
    NODE_FAILED = "NODE_FAILED"
    RETRY_SCHEDULED = "RETRY_SCHEDULED"

class WorkflowEvent(BaseModel):
    event_id: str
    event_type: WorkflowEventType
    workflow_instance_id: str
    node_execution_id: Optional[str] = None
    sequence: int
    timestamp: str  # Kept outside hash for determinism
    payload: Dict[str, Any] = Field(default_factory=dict)
    
    def generate_payload_hash(self) -> str:
        """
        Deterministic hash based only on sequence, event_type, instance, execution, and payload.
        Timestamp is strictly EXCLUDED to guarantee reproducibility on Replay.
        """
        data = f"{self.sequence}:{self.event_type}:{self.workflow_instance_id}:{self.node_execution_id or 'NONE'}:{json.dumps(self.payload, sort_keys=True)}"
        return f"wevt:{hashlib.sha256(data.encode('utf-8')).hexdigest()}"

class EventStore:
    """
    Interface for the Event Store (Append-only).
    Will be implemented with a real persistence layer later.
    """
    def append(self, event: WorkflowEvent) -> None:
        raise NotImplementedError
        
    def get_events_for_instance(self, instance_id: str) -> list[WorkflowEvent]:
        raise NotImplementedError
