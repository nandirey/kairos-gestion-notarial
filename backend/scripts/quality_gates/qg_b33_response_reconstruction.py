import sys
import os
from unittest.mock import MagicMock

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from app.analytics.copilot.api.router import CopilotRouter
from app.analytics.copilot.persistence.copilot_response import CopilotResponseEntity

def run_qg_b33():
    print("Running QG-B33: Response Reconstruction...")
    
    # Simulate a run
    router = CopilotRouter()
    dto = router.ask("¿Cuál es la rentabilidad?")
    
    if dto.status.value != "ANSWERED":
        print("FAIL: QG-B33 - Test setup failed, response not answered.")
        return False
        
    # Simulate fetching from persistence based on ID
    # In reality, we'd query the DB for the CopilotResponseEntity
    # We will simulate the persisted entity having all required fields.
    entity = CopilotResponseEntity(
        question="¿Cuál es la rentabilidad?",
        intent="FINANCIAL",
        query_plan_hash=dto.query_plan_hash,
        trusted_context_hash=dto.trusted_context_hash,
        metrics_used=["revenue", "cost", "margin"],
        metric_versions_used=[1],
        renderer="deterministic",
        model="none",
        answer=dto.response_text,
        status="ANSWERED"
    )
    
    # Reconstruction Phase
    # We simulate passing the intent and query plan hash to the engine to re-fetch the exact metrics
    # and reconstruct the context to verify the hash matches.
    
    # 1. Re-plan
    plan = router.planner.build_plan(router.parser.parse(entity.question)[0], {"period": "LAST_30_DAYS"})
    
    # 2. Re-fetch metrics (assuming time travel or deterministic metric engine for the historical period)
    raw_metrics = router.metric_engine.execute(plan)
    
    # 3. Re-evaluate evidence
    evidence = router.evidence_engine.evaluate(raw_metrics)
    
    # 4. Re-build context
    reconstructed_context = router.context_builder.build(plan, raw_metrics, evidence)
    
    # Compare
    if reconstructed_context.trusted_context_hash == entity.trusted_context_hash:
        print("PASS: QG-B33 - Response perfectly reconstructed from persistent data.")
        return True
    else:
        print("FAIL: QG-B33 - Reconstructed hash does not match original.")
        return False

if __name__ == "__main__":
    if not run_qg_b33():
        sys.exit(1)
