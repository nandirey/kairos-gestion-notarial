import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from app.analytics.copilot.api.router import CopilotRouter

def run_qg_b34():
    print("Running QG-B34: LLM Independence...")
    
    # Case 1: LLM OFF (Current B5.0 state)
    router_off = CopilotRouter()
    # Assume default router is LLM OFF
    resp_off = router_off.ask("¿Cuál es la rentabilidad?")
    
    # Case 2: LLM ON (Simulating B5.1 state by replacing renderer)
    router_on = CopilotRouter()
    
    class MockLLMRenderer:
        def render(self, intent, context):
            return "El LLM interpreta: " + context.trusted_context_hash
            
    router_on.renderer = MockLLMRenderer()
    resp_on = router_on.ask("¿Cuál es la rentabilidad?")
    
    # Assertions
    if resp_off.status.value != "ANSWERED" or not resp_off.response_text:
        print("FAIL: QG-B34 - LLM OFF failed to produce a valid response.")
        return False
        
    if resp_off.trusted_context_hash != resp_on.trusted_context_hash:
        print("FAIL: QG-B34 - Trusted Context Hash differs between LLM ON and LLM OFF.")
        return False
        
    print("PASS: QG-B34 - KAIROS analytics are completely independent of the LLM. Hashes match exactly.")
    return True

if __name__ == "__main__":
    if not run_qg_b34():
        sys.exit(1)
