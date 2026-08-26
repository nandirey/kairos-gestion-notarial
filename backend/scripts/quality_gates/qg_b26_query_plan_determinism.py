import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from app.analytics.copilot.domain.models import Intent
from app.analytics.copilot.services.parser_planner import QueryPlanner

def run_qg_b26():
    print("Running QG-B26: Query Plan Determinism...")
    planner = QueryPlanner()
    
    # Same intent and entities
    intent = Intent.FINANCIAL
    entities = {"period": "LAST_30_DAYS"}
    
    plan1 = planner.build_plan(intent, entities)
    plan2 = planner.build_plan(intent, entities)
    
    if plan1.query_plan_hash and plan1.query_plan_hash == plan2.query_plan_hash:
        print("PASS: QG-B26 - Query plan hashes match deterministically.")
        return True
    else:
        print("FAIL: QG-B26 - Hashes do not match.")
        return False

if __name__ == "__main__":
    if not run_qg_b26():
        sys.exit(1)
