import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

from app.automation.domain.models import ActionIntent, ExecutionRequest, ExecutionState
from app.automation.services.action_registry import ActionRegistry, ActionDefinition
from app.automation.services.execution_engine import ExecutionEngine
from app.automation.infrastructure.providers.mock_drive_provider import MockDriveProvider

def _run_qg(name: str, check_fn) -> bool:
    print(f"Running {name}...", end=" ")
    try:
        if check_fn():
            print("PASS")
            return True
        else:
            print("FAIL (Condition not met)")
            return False
    except Exception as e:
        print(f"FAIL (Exception: {str(e)})")
        return False

def run_all():
    print("\n=======================================================")
    print(" KAIROS Automation Engine Certification (C2 Foundation) ")
    print("=======================================================\n")
    
    registry = ActionRegistry()
    registry.register(
        ActionDefinition(action_type="CREATE_DOCUMENT", version=1, input_schema={}),
        MockDriveProvider().handle_create_document
    )
    
    # We use isolated engines to test QG scenarios purely
    
    def qg_c11_c12_c14_basic_execution():
        engine = ExecutionEngine(registry)
        intent = ActionIntent(
            action_type="CREATE_DOCUMENT",
            target={"expediente_id": "EXP-001"},
            payload={"template": "TEST_DOC"},
            source_decision_id="DEC-001"
        )
        request = ExecutionRequest(request_id="REQ-001", decision_id="DEC-001", action_intent=intent)
        record = engine.execute(request)
        
        return (
            record.status == ExecutionState.SUCCEEDED and
            len(record.attempts) == 1 and
            record.attempts[0].status == "SUCCESS" and
            record.execution_hash is not None and
            record.attempts[0].result_hash is not None
        )
        
    def qg_c13_duplicate_execution():
        engine = ExecutionEngine(registry)
        intent = ActionIntent(
            action_type="CREATE_DOCUMENT",
            target={"expediente_id": "EXP-DUP"},
            payload={"template": "TEST_DOC"},
            source_decision_id="DEC-DUP"
        )
        req1 = ExecutionRequest(request_id="REQ-DUP-1", decision_id="DEC-DUP", action_intent=intent)
        req2 = ExecutionRequest(request_id="REQ-DUP-2", decision_id="DEC-DUP", action_intent=intent)
        
        # Exact same intent = exact same idempotency_key
        assert req1.action_intent.generate_idempotency_key() == req2.action_intent.generate_idempotency_key()
        
        rec1 = engine.execute(req1)
        rec2 = engine.execute(req2)
        
        # Second execution should yield the EXACT same record state due to idempotency lock
        return (
            rec1.status == ExecutionState.SUCCEEDED and
            rec1.execution_id == rec2.execution_id
        )

    def qg_c16_c17_retry_and_failure_classification():
        engine = ExecutionEngine(registry)
        # 1. Non-retryable
        intent_auth = ActionIntent(
            action_type="CREATE_DOCUMENT",
            target={"simulate_error": "UNAUTHORIZED"},
            payload={},
            source_decision_id="DEC-AUTH"
        )
        req_auth = ExecutionRequest(request_id="REQ-AUTH", decision_id="DEC-AUTH", action_intent=intent_auth)
        rec_auth = engine.execute(req_auth)
        
        # Should fail immediately after 1 attempt
        pass_auth = rec_auth.status == ExecutionState.FAILED and len(rec_auth.attempts) == 1
        
        # 2. Retryable (Timeout)
        intent_timeout = ActionIntent(
            action_type="CREATE_DOCUMENT",
            target={"simulate_error": "NETWORK_TIMEOUT"},
            payload={},
            source_decision_id="DEC-TIME"
        )
        req_timeout = ExecutionRequest(request_id="REQ-TIME", decision_id="DEC-TIME", action_intent=intent_timeout)
        rec_timeout = engine.execute(req_timeout)
        
        # Should exhaust all 3 attempts
        pass_timeout = rec_timeout.status == ExecutionState.FAILED and len(rec_timeout.attempts) == 3
        
        return pass_auth and pass_timeout

    def qg_c21_ambiguous_outcome():
        engine = ExecutionEngine(registry)
        intent = ActionIntent(
            action_type="CREATE_DOCUMENT",
            target={"simulate_error": "TIMEOUT_AFTER_SIDE_EFFECT"},
            payload={},
            source_decision_id="DEC-AMB"
        )
        request = ExecutionRequest(request_id="REQ-AMB", decision_id="DEC-AMB", action_intent=intent)
        
        # In our engine, TIMEOUT_AFTER_SIDE_EFFECT raises an exception.
        # The engine marks it FAILED, and triggers RetryWait.
        # On Attempt 2, the MockDriveProvider sees the same idempotency key in its `created_documents` state
        # and raises DUPLICATE. The engine catches DUPLICATE and resolves the whole execution as SUCCEEDED.
        
        record = engine.execute(request)
        
        return (
            record.status == ExecutionState.SUCCEEDED and
            len(record.attempts) == 2 and
            record.attempts[0].status == "FAILED" and
            record.attempts[0].error_code == "TIMEOUT_AFTER_SIDE_EFFECT" and
            record.attempts[1].status == "SUCCESS" and 
            record.attempts[1].provider_reference == "recovered-via-idempotency"
        )
        
    def qg_c22_c23_idempotency_stability_and_replay():
        intent1 = ActionIntent(
            action_type="SEND_EMAIL",
            target={"email": "test@test.com"},
            payload={"body": "Hello"},
            source_decision_id="DEC-100"
        )
        key1 = intent1.generate_idempotency_key()
        
        intent2 = ActionIntent(
            action_type="SEND_EMAIL",
            target={"email": "test@test.com"},
            payload={"body": "Hello"},
            source_decision_id="DEC-100"
        )
        key2 = intent2.generate_idempotency_key()
        
        # Re-creating the exact object from data produces the exact same hash
        return key1 == key2 and key1.startswith("idem:")

    results = [
        _run_qg("QG-C11/12/14 (Execution Determinism & Traceability)", qg_c11_c12_c14_basic_execution),
        _run_qg("QG-C13 (Duplicate Execution Protection)", qg_c13_duplicate_execution),
        _run_qg("QG-C16/17 (Retry Determinism & Failure Classification)", qg_c16_c17_retry_and_failure_classification),
        _run_qg("QG-C21 (Provider Ambiguous Outcome Recovery)", qg_c21_ambiguous_outcome),
        _run_qg("QG-C22/23 (Idempotency Stability & Replay Chain)", qg_c22_c23_idempotency_stability_and_replay)
    ]
    
    print("\n-------------------------------------------------------")
    if all(results):
        print("EXECUTION FOUNDATION (C2) CLEAR")
        sys.exit(0)
    else:
        print("QG FAILED")
        sys.exit(1)

if __name__ == "__main__":
    run_all()
