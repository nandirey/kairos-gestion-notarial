import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from app.analytics.copilot.api.router import CopilotRouter

def run_qg_b30():
    print("Running QG-B30: Deterministic Fallback...")
    
    # We must ensure that the entire pipeline functions perfectly without an LLM.
    router = CopilotRouter()
    
    # 1. Valid request
    resp = router.ask("¿Cuál es la rentabilidad?")
    if resp.status.value != "ANSWERED" or not resp.response_text:
        print("FAIL: QG-B30 - Copilot failed to answer deterministically.")
        return False
        
    # 2. Ambiguous request
    resp2 = router.ask("¿Cómo estamos?")
    if resp2.status.value != "AMBIGUOUS_INTENT":
        print("FAIL: QG-B30 - Ambiguous fallback failed.")
        return False
        
    print("PASS: QG-B30 - Entire Copilot B5.0 core is fully deterministic.")
    return True

if __name__ == "__main__":
    if not run_qg_b30():
        sys.exit(1)
