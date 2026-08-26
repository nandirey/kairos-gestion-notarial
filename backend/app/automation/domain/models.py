import json
import hashlib
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
from .state import ExecutionState

class ActionIntent(BaseModel):
    action_type: str
    target: Dict[str, Any]
    payload: Dict[str, Any]
    resource: Optional[Dict[str, Any]] = None
    source_decision_id: str
    policy_context: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    idempotency_key: Optional[str] = None
    action_hash: Optional[str] = None
    
    def generate_idempotency_key(self) -> str:
        d = {
            "source_decision_id": self.source_decision_id,
            "action_type": self.action_type,
            "target": dict(sorted(self.target.items())),
            "payload": dict(sorted(self.payload.items()))
        }
        canonical = json.dumps(d, sort_keys=True, separators=(',', ':'))
        return "idem:" + hashlib.sha256(canonical.encode('utf-8')).hexdigest()

class ExecutionRequest(BaseModel):
    request_id: str
    decision_id: str
    action_intent: ActionIntent
    request_hash: Optional[str] = None
    
    def calculate_hash(self) -> str:
        d = {
            "request_id": self.request_id,
            "decision_id": self.decision_id,
            "idempotency_key": self.action_intent.idempotency_key
        }
        canonical = json.dumps(d, sort_keys=True, separators=(',', ':'))
        return "req:" + hashlib.sha256(canonical.encode('utf-8')).hexdigest()

class ExecutionAttempt(BaseModel):
    attempt_id: str
    number: int
    started_at: str
    completed_at: Optional[str] = None
    status: str
    error_code: Optional[str] = None
    provider_operation_id: Optional[str] = None
    provider_reference: Optional[str] = None
    result_hash: Optional[str] = None
    
    def calculate_hash(self, request_hash: str) -> str:
        d = {
            "attempt_id": self.attempt_id,
            "number": self.number,
            "status": self.status,
            "error_code": self.error_code,
            "provider_operation_id": self.provider_operation_id,
            "provider_reference": self.provider_reference,
            "request_hash": request_hash
        }
        canonical = json.dumps(d, sort_keys=True, separators=(',', ':'))
        return "res:" + hashlib.sha256(canonical.encode('utf-8')).hexdigest()

class ExecutionRecord(BaseModel):
    execution_id: str
    request_id: str
    provider: Optional[str] = None
    provider_operation_id: Optional[str] = None
    status: ExecutionState = ExecutionState.PENDING
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    completed_at: Optional[str] = None
    attempts: List[ExecutionAttempt] = Field(default_factory=list)
    execution_hash: Optional[str] = None
    
    def calculate_hash(self, request_hash: str) -> str:
        d = {
            "execution_id": self.execution_id,
            "request_id": self.request_id,
            "request_hash": request_hash
        }
        canonical = json.dumps(d, sort_keys=True, separators=(',', ':'))
        return "exec:" + hashlib.sha256(canonical.encode('utf-8')).hexdigest()
