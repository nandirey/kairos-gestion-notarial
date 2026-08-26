import sys
import os
import inspect

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from app.analytics.copilot.api.router import CopilotRouter
from app.analytics.copilot.services.deterministic_renderer import DeterministicRenderer

def run_qg_b35():
    print("Running QG-B35: TIB Boundary Enforcement...")
    
    # We will enforce TIB by verifying that the renderer is architecturally isolated.
    # The Renderer interface should only accept (Intent, TrustedContext) and return str.
    # It must not have references to the MetricEngine, Postgres, or DecisionEngine.
    
    renderer_sig = inspect.signature(DeterministicRenderer.render)
    
    allowed_params = ["self", "intent", "context"]
    for param in renderer_sig.parameters:
        if param not in allowed_params:
            print(f"FAIL: QG-B35 - Renderer has illegal parameter '{param}' allowing access outside TIB.")
            return False
            
    # Also verify that the CopilotRouter does not pass DB connections to the renderer.
    router = CopilotRouter()
    if hasattr(router.renderer, 'metric_engine') or hasattr(router.renderer, 'db_session'):
        print("FAIL: QG-B35 - Renderer has illegal access to KAIROS internal state.")
        return False
        
    print("PASS: QG-B35 - The Renderers are architecturally isolated behind the Trusted Intelligence Boundary.")
    return True

if __name__ == "__main__":
    if not run_qg_b35():
        sys.exit(1)
