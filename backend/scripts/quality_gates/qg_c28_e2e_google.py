import os
import sys
import uuid
import time
from dotenv import load_dotenv

# Agregar el directorio raíz de backend al path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.automation.infrastructure.providers.google.drive_provider import DriveProvider
from app.automation.domain.models import ExecutionRequest, ActionIntent
from app.automation.services.execution_engine import ExecutionEngine
from app.automation.services.action_registry import ActionRegistry, ActionDefinition
from app.automation.services.capability_registry import CapabilityRegistry
from app.automation.infrastructure.provider_registry import ProviderRegistry

# ---------------------------------------------------------
# Mocks de la capa de Análisis y Decisión (A construirse en C3/C4)
# ---------------------------------------------------------
class AnalyticsSignal:
    def __init__(self, risk_score: float, context: dict):
        self.risk_score = risk_score
        self.context = context

class DecisionResult:
    def __init__(self, decision_id: str, action_type: str, target: dict, payload: dict):
        self.decision_id = decision_id
        self.action_type = action_type
        self.target = target
        self.payload = payload

class MockDecisionEngine:
    """Simula el motor de decisiones tomando una señal analítica y produciendo una decisión determinística"""
    def evaluate(self, signal: AnalyticsSignal) -> DecisionResult:
        print(f"  [DecisionEngine] Recibida señal analítica: SLA_RISK = {signal.risk_score}")
        if signal.risk_score > 0.8:
            print("  [DecisionEngine] Riesgo alto detectado. Decisión: Crear carpeta de escalamiento.")
            return DecisionResult(
                decision_id=str(uuid.uuid4()),
                action_type="CREATE_DRIVE_FOLDER",
                target={"type": "provider", "name": "google_workspace_drive"},
                payload={"name": f"ESCALAMIENTO_SLA_RISK_{signal.risk_score}"}
            )
        else:
            print("  [DecisionEngine] Riesgo bajo. No se requiere acción.")
            return None

def run_qg_c28():
    print("=== QG-C28: E2E Decision -> Automation -> Google ===")
    load_dotenv()
    
    parent_folder_id = os.getenv("GOOGLE_KAIROS_TEST_FOLDER_ID")
    if not parent_folder_id:
        print("ERROR: GOOGLE_KAIROS_TEST_FOLDER_ID no está configurado.")
        sys.exit(1)
        
    print("\n[1] Inicializando Registros y Motores...")
    
    # Provider Registry
    provider_registry = ProviderRegistry()
    drive_provider = DriveProvider()
    provider_registry.register("google_workspace_drive", drive_provider)
    
    # Capability Registry
    capability_registry = CapabilityRegistry()
    capability_registry.register("document.create", "google_workspace_drive")
    
    # Action Registry
    action_registry = ActionRegistry()
    action_registry.register(
        ActionDefinition(action_type="CREATE_DRIVE_FOLDER", version=1, input_schema={}),
        None # El handler directo no se usa si usamos Capability+Provider routing
    )
    
    # Automation Engine (ExecutionEngine)
    automation_engine = ExecutionEngine(
        action_registry=action_registry,
        cap_registry=capability_registry,
        prov_registry=provider_registry
    )
    
    decision_engine = MockDecisionEngine()
    
    print("\n[2] Inyectando Señal Analítica (SLA_RISK = 0.87)...")
    signal = AnalyticsSignal(risk_score=0.87, context={"expediente": "EXP-123"})
    
    print("\n[3] Ejecutando Motor de Decisiones...")
    decision = decision_engine.evaluate(signal)
    
    if not decision:
        print("Fallo E2E: No se produjo decisión.")
        sys.exit(1)
        
    print("\n[4] Traduciendo DecisionResult a ActionIntent...")
    intent = ActionIntent(
        action_type=decision.action_type,
        target=decision.target,
        payload={
            "name": decision.payload["name"],
            "parent_id": parent_folder_id
        },
        source_decision_id=decision.decision_id
    )
    request = ExecutionRequest(
        request_id=str(uuid.uuid4()),
        decision_id=decision.decision_id,
        action_intent=intent
    )
    
    print(f"  [ActionIntent] Tipo: {intent.action_type}, Target: {intent.target['name']}")
    
    print("\n[5] Ejecutando Automation Engine (hacia Google Drive)...")
    # Para que funcione con nuestro ExecutionEngine modificado, necesitamos pasarle
    # El Capability/Provider correcto. Sin embargo, nuestro engine busca la capability 
    # de forma exacta. Vamos a registrar el action_type como capability temporalmente para el test
    capability_registry.register("CREATE_DRIVE_FOLDER", "google_workspace_drive")
    
    record = automation_engine.execute(request)
    
    print(f"\n[6] Resultado Final de Ejecución (ExecutionRecord):")
    print(f"  Status: {record.status}")
    print(f"  Provider: {record.provider}")
    print(f"  Provider Operation ID: {record.provider_operation_id}")
    print(f"  Attempts: {len(record.attempts)}")
    
    if record.status.name == "SUCCEEDED":
        print("\n[OK] QG-C28 PASSED: Flujo E2E validado correctamente.")
        print(f"POR FAVOR: Ve a Google Drive y elimina manualmente la carpeta '{decision.payload['name']}' (ID: {record.provider_operation_id})")
    else:
        print("\n[ERROR] QG-C28 FAILED: La ejecución no fue exitosa.")
        sys.exit(1)

if __name__ == "__main__":
    run_qg_c28()
