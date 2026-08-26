import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from app.analytics.copilot.domain.models import Intent, QueryPlan, TrustedMetric, EvidenceProvenance, Evidence, EvidenceStatus
from app.analytics.copilot.services.trusted_context_builder import TrustedContextBuilder

def run_qg_b29():
    print("Running QG-B29: Provenance Integrity...")
    
    plan = QueryPlan(intent=Intent.FINANCIAL, metrics=["revenue"], dimensions=[], period="LAST_30_DAYS", query_plan_hash="hash")
    
    m1 = TrustedMetric(
        name="revenue",
        value=100.0,
        provenance=EvidenceProvenance(
            metric_name="revenue", metric_version=1, source_projection="proj",
            period_from="2026-08-01", period_to="2026-08-25", unit="USD", record_count=42
        )
    )
    
    evidence = Evidence(status=EvidenceStatus.VALID)
    builder = TrustedContextBuilder()
    context = builder.build(plan, [m1], evidence)
    
    for metric in context.metrics:
        if not hasattr(metric, 'provenance') or not metric.provenance:
            print("FAIL: QG-B29 - Metric missing provenance.")
            return False
            
    print("PASS: QG-B29 - All metrics contain provenance integrity.")
    return True

if __name__ == "__main__":
    if not run_qg_b29():
        sys.exit(1)
