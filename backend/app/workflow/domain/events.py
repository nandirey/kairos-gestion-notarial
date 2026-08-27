import hashlib
import json
from enum import Enum
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field

from typing import Protocol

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
    workflow_instance_id: str
    sequence: int
    aggregate_version: int
    event_type: WorkflowEventType
    payload: Dict[str, Any] = Field(default_factory=dict)
    payload_hash: str
    previous_event_hash: Optional[str] = None
    event_hash: str
    created_at: str  # Kept outside hash for determinism
    
    @classmethod
    def create(cls, event_id: str, workflow_instance_id: str, sequence: int, event_type: WorkflowEventType, 
               payload: Dict[str, Any], previous_event_hash: Optional[str], created_at: str) -> "WorkflowEvent":
        
        # 1. sequence == aggregate_version
        aggregate_version = sequence
        if sequence < 1:
            raise ValueError("Sequence must be >= 1")
            
        # 2. payload_hash (only payload structure)
        payload_hash = f"pl:{hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()}"
        
        # 3. event_hash (deterministic business hash)
        event_data = f"{payload_hash}:{previous_event_hash or 'NONE'}:{sequence}:{event_type.value}:{workflow_instance_id}"
        event_hash = f"wevt:{hashlib.sha256(event_data.encode('utf-8')).hexdigest()}"
        
        return cls(
            event_id=event_id,
            workflow_instance_id=workflow_instance_id,
            sequence=sequence,
            aggregate_version=aggregate_version,
            event_type=event_type,
            payload=payload,
            payload_hash=payload_hash,
            previous_event_hash=previous_event_hash,
            event_hash=event_hash,
            created_at=created_at
        )

class ConcurrencyException(Exception):
    """Raised when OCC fails due to a mismatched expected_version."""
    pass

class EventStore(Protocol):
    """
    Protocol for the Event Store (Append-only) with OCC.
    """
    def append(self, event: WorkflowEvent, expected_version: int) -> None:
        """
        Appends an event.
        Raises ConcurrencyException if current_version != expected_version.
        """
        ...
        
    def get_stream(self, instance_id: str) -> list[WorkflowEvent]:
        """
        Loads the entire history of a workflow instance.
        """
        ...
        
    def get_version(self, instance_id: str) -> int:
        """
        Gets the current version of the aggregate. Returns 0 if no events exist.
        """
        ...
