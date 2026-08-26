import sys
import os

# Adjust path to import app modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from app.analytics.copilot.domain.models import Intent, QueryPlan, TrustedMetric, EvidenceProvenance, Evidence, EvidenceStatus, Confidence
from app.analytics.copilot.services.trusted_context_builder import TrustedContextBuilder

def run_qg_b25():
    print("Running QG-B25: Trusted Context Integrity...")
    builder = TrustedContextBuilder()
    
    plan = QueryPlan(intent=Intent.FINANCIAL, metrics=["revenue"], dimensions=["workflow_type"], period="LAST_30_DAYS", query_plan_hash="hash123")
    
    m1 = TrustedMetric(
        name="revenue",
        value=100.0,
        provenance=EvidenceProvenance(
            metric_name="revenue", metric_version=1, source_projection="proj",
            period_from="2026-08-01", period_to="2026-08-25", unit="USD", record_count=42
        )
    )
    
    evidence = Evidence(status=EvidenceStatus.VALID, confidence=Confidence.HIGH)
    
    # Build 1
    ctx1 = builder.build(plan, [m1], evidence)
    hash1 = ctx1.trusted_context_hash
    
    # Build 2 (same data)
    ctx2 = builder.build(plan, [m1], evidence)
    hash2 = ctx2.trusted_context_hash
    
    if hash1 == hash2:
        print("PASS: QG-B25 - Trusted context hash is deterministic.")
        return True
    else:
        print("FAIL: QG-B25 - Hashes do not match for identical data.")
        return False

if __name__ == "__main__":
    if not run_qg_b25():
        sys.exit(1)
