import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from app.analytics.copilot.domain.models import Intent, QueryPlan, Evidence, EvidenceStatus
from app.analytics.copilot.services.trusted_context_builder import TrustedContextBuilder
from app.analytics.copilot.services.deterministic_renderer import DeterministicRenderer

def run_qg_b27():
    print("Running QG-B27: No Evidence -> No Answer...")
    
    plan = QueryPlan(intent=Intent.FINANCIAL, metrics=["revenue"], dimensions=[], period="LAST_30_DAYS", query_plan_hash="hash")
    evidence = Evidence(status=EvidenceStatus.INSUFFICIENT_DATA, reason="Empty dataset")
    
    builder = TrustedContextBuilder()
    context = builder.build(plan, [], evidence)
    
    renderer = DeterministicRenderer()
    response_text = renderer.render(Intent.FINANCIAL, context)
    
    if "No hay datos suficientes" in response_text:
        print("PASS: QG-B27 - Renderer safely rejected answering due to lack of evidence.")
        return True
    else:
        print("FAIL: QG-B27 - Renderer attempted to answer without sufficient evidence.")
        return False

if __name__ == "__main__":
    if not run_qg_b27():
        sys.exit(1)
