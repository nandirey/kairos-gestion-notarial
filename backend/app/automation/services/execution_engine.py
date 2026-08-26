import uuid
from datetime import datetime
from typing import Dict, Any

from ..domain.models import ExecutionRequest, ExecutionRecord, ExecutionAttempt
from ..domain.state import ExecutionState
from .action_registry import ActionRegistry
from .capability_registry import CapabilityRegistry
from .resource_resolver import ResourceResolver
from ..infrastructure.provider_registry import ProviderRegistry
from ..infrastructure.provider_contract import ProviderOutcome
from .retry_policy import RetryPolicy

class ExecutionEngine:
    def __init__(self, action_registry: ActionRegistry, cap_registry: CapabilityRegistry, prov_registry: ProviderRegistry, resource_resolver: ResourceResolver = None):
        self.action_registry = action_registry
        self.cap_registry = cap_registry
        self.prov_registry = prov_registry
        self.resource_resolver = resource_resolver or ResourceResolver()
        # Simplistic in-memory DB to enforce idempotent locks (QG-C13)
        self._locks: Dict[str, ExecutionRecord] = {}
        
    def execute(self, request: ExecutionRequest) -> ExecutionRecord:
        # Generate IDEMPOTENCY KEY
        if not request.action_intent.idempotency_key:
            request.action_intent.idempotency_key = request.action_intent.generate_idempotency_key()
            
        idem_key = request.action_intent.idempotency_key
        
        # QG-C13: Duplicate Protection / Idempotent Execution Lock
        if idem_key in self._locks:
            existing_record = self._locks[idem_key]
            if existing_record.status == ExecutionState.SUCCEEDED:
                # Already succeeded. Safe to ignore.
                return existing_record
            elif existing_record.status in [ExecutionState.EXECUTING, ExecutionState.RETRY_WAIT]:
                # Currently in progress
                return existing_record
            
            # If it FAILED, we might want to let it through to try again depending on the rules,
            # but for this foundational engine, we assume the initial ExecutionRequest drives the full retry loop.
            record = existing_record
        else:
            if not request.request_hash:
                request.request_hash = request.calculate_hash()
                
            record = ExecutionRecord(
                execution_id=f"exec-{uuid.uuid4().hex[:8]}",
                request_id=request.request_id,
                status=ExecutionState.PENDING
            )
            record.execution_hash = record.calculate_hash(request.request_hash)
            self._locks[idem_key] = record

        # STATE: PENDING -> VALIDATING
        record.status = ExecutionState.VALIDATING
        try:
            definition = self.action_registry.get_definition(request.action_intent.action_type)
            capability = self.cap_registry.resolve(request.action_intent.action_type)
            provider = self.prov_registry.get_provider(capability)
        except ValueError as e:
            record.status = ExecutionState.FAILED
            self._add_attempt(record, request.request_hash, "INVALID_REQUEST", "FAILED")
            return record

        # STATE: VALIDATING -> AUTHORIZED
        # QG-C33: Resolve resource binding if present
        if request.action_intent.resource:
            try:
                resolved_id = self.resource_resolver.resolve(request.action_intent.resource)
                request.action_intent.resource["resolved_id"] = resolved_id
            except PermissionError as e:
                record.status = ExecutionState.FAILED
                self._add_attempt(record, request.request_hash, "UNAUTHORIZED_RESOURCE", str(e))
                return record
                
        record.status = ExecutionState.AUTHORIZED
        
        # We loop to handle retries inline for testing (in a real system, this yields to a queue)
        attempt_num = len(record.attempts) + 1
        
        while attempt_num <= 3 and record.status not in [ExecutionState.SUCCEEDED, ExecutionState.FAILED]:
            record.status = ExecutionState.EXECUTING
            
            started_at = datetime.utcnow().isoformat()
            
            # Exec Provider
            try:
                # Provide request context to provider contract
                result = provider.execute(request, idem_key)
                
                if result.outcome == ProviderOutcome.SUCCESS:
                    attempt = ExecutionAttempt(
                        attempt_id=f"att-{uuid.uuid4().hex[:8]}",
                        number=attempt_num,
                        started_at=started_at,
                        completed_at=datetime.utcnow().isoformat(),
                        status="SUCCESS",
                        provider_operation_id=result.provider_operation_id,
                        provider_reference=result.external_resource_id,
                        error_code=None
                    )
                    attempt.result_hash = attempt.calculate_hash(request.request_hash)
                    record.attempts.append(attempt)
                    record.status = ExecutionState.SUCCEEDED
                    record.provider = result.provider_name
                    record.provider_operation_id = result.provider_operation_id
                    break
                    
                elif result.outcome == ProviderOutcome.DUPLICATE:
                    attempt = ExecutionAttempt(
                        attempt_id=f"att-{uuid.uuid4().hex[:8]}",
                        number=attempt_num,
                        started_at=started_at,
                        completed_at=datetime.utcnow().isoformat(),
                        status="SUCCESS",
                        provider_operation_id=result.provider_operation_id,
                        provider_reference="recovered-via-idempotency",
                        error_code=None
                    )
                    attempt.result_hash = attempt.calculate_hash(request.request_hash)
                    record.attempts.append(attempt)
                    record.status = ExecutionState.SUCCEEDED
                    record.provider = result.provider_name
                    record.provider_operation_id = result.provider_operation_id
                    break
                    
                else: # RETRYABLE_FAILURE, TERMINAL_FAILURE, AMBIGUOUS_OUTCOME
                    error_code = result.outcome
                    attempt = ExecutionAttempt(
                        attempt_id=f"att-{uuid.uuid4().hex[:8]}",
                        number=attempt_num,
                        started_at=started_at,
                        completed_at=datetime.utcnow().isoformat(),
                        status="FAILED",
                        error_code=error_code,
                        provider_operation_id=result.provider_operation_id
                    )
                    attempt.result_hash = attempt.calculate_hash(request.request_hash)
                    record.attempts.append(attempt)
                    print(f"Provider returned failure: {error_code} - {getattr(result, 'error_message', '')}")
                    
                    if error_code in [ProviderOutcome.RETRYABLE_FAILURE, ProviderOutcome.AMBIGUOUS_OUTCOME]:
                        record.status = ExecutionState.RETRY_WAIT
                        attempt_num += 1
                    else: # TERMINAL_FAILURE
                        record.status = ExecutionState.FAILED
                        break
                        
            except Exception as e:
                import traceback
                traceback.print_exc()
                # Fallback safety net for unexpected crashes inside provider
                error_code = "TERMINAL_FAILURE"
                attempt = ExecutionAttempt(
                    attempt_id=f"att-{uuid.uuid4().hex[:8]}",
                    number=attempt_num,
                    started_at=started_at,
                    completed_at=datetime.utcnow().isoformat(),
                    status="FAILED",
                    error_code=error_code
                )
                attempt.result_hash = attempt.calculate_hash(request.request_hash)
                record.attempts.append(attempt)
                record.status = ExecutionState.FAILED
                break
        
        record.completed_at = datetime.utcnow().isoformat()
        return record
        
    def _add_attempt(self, record: ExecutionRecord, req_hash: str, error_code: str, status: str):
        attempt = ExecutionAttempt(
            attempt_id=f"att-{uuid.uuid4().hex[:8]}",
            number=len(record.attempts) + 1,
            started_at=datetime.utcnow().isoformat(),
            completed_at=datetime.utcnow().isoformat(),
            status=status,
            error_code=error_code
        )
        attempt.result_hash = attempt.calculate_hash(req_hash)
        record.attempts.append(attempt)
