from typing import Protocol, Dict, Any, Optional
from pydantic import BaseModel
from ..domain.models import ExecutionRequest

class ProviderOutcome(str):
    SUCCESS = "SUCCESS"
    DUPLICATE = "DUPLICATE"
    RETRYABLE_FAILURE = "RETRYABLE_FAILURE"
    TERMINAL_FAILURE = "TERMINAL_FAILURE"
    AMBIGUOUS_OUTCOME = "AMBIGUOUS_OUTCOME"

class ProviderResult(BaseModel):
    outcome: str
    provider_name: str
    provider_operation_id: Optional[str] = None
    external_resource_id: Optional[str] = None
    error_message: Optional[str] = None
    result_hash: Optional[str] = None
    error_code: Optional[str] = None
    metadata: Dict[str, Any] = {}

class ProviderAdapter(Protocol):
    def execute(self, request: ExecutionRequest, idempotency_key: str) -> ProviderResult:
        ...
