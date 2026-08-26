import os
import sys
import uuid
from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.automation.infrastructure.providers.google.drive_provider import DriveProvider
from app.automation.domain.models import ExecutionRequest, ActionIntent
from app.automation.services.execution_engine import ExecutionEngine
from app.automation.services.action_registry import ActionRegistry, ActionDefinition
from app.automation.services.capability_registry import CapabilityRegistry
from app.automation.infrastructure.provider_registry import ProviderRegistry
from app.automation.infrastructure.provider_contract import ProviderResult, ProviderOutcome

class NetworkDropSimulatorProvider:
    """
    Envoltura (Wrapper) alrededor del DriveProvider real.
    Permite que la creación física ocurra en Google, pero corta la conexión (simulada) 
    antes de que KAIROS reciba el acuse de recibo en el primer intento.
    """
    def __init__(self, real_provider: DriveProvider):
        self.real_provider = real_provider
        self.attempts = 0

    def execute(self, request: ExecutionRequest, idempotency_key: str) -> ProviderResult:
        self.attempts += 1
        
        # Ejecutar la acción real contra Google Drive
        print(f"    [Provider Simulator] Ejecutando intento #{self.attempts} contra Google...")
        real_result = self.real_provider.execute(request, idempotency_key)
        
        if self.attempts == 1 and real_result.outcome == ProviderOutcome.SUCCESS:
            print("    [Provider Simulator] Creación exitosa en Google. ¡Simulando CAÍDA DE RED de retorno!")
            # Simulamos que la red se cayó y no pudimos leer el JSON de respuesta
            # Esto hará que DriveProvider atrape la excepción y devuelva AMBIGUOUS_OUTCOME (o nosotros lo devolvemos)
            return ProviderResult(
                outcome=ProviderOutcome.AMBIGUOUS_OUTCOME,
                provider_name="google_workspace_drive",
                provider_operation_id=None,
                error_message="Simulated connection timeout after side-effect"
            )
            
        return real_result

def run_qg_c31():
    print("=== QG-C31: Ambiguous Outcome Recovery ===")
    load_dotenv()
    
    parent_folder_id = os.getenv("GOOGLE_KAIROS_TEST_FOLDER_ID")
    
    provider_registry = ProviderRegistry()
    real_drive_provider = DriveProvider()
    simulator_provider = NetworkDropSimulatorProvider(real_drive_provider)
    
    provider_registry.register("google_workspace_drive", simulator_provider)
    
    capability_registry = CapabilityRegistry()
    capability_registry.register("CREATE_DRIVE_FOLDER", "google_workspace_drive")
    
    action_registry = ActionRegistry()
    action_registry.register(ActionDefinition(action_type="CREATE_DRIVE_FOLDER", version=1, input_schema={}), None)
    
    automation_engine = ExecutionEngine(action_registry, capability_registry, provider_registry)
    
    decision_id = str(uuid.uuid4())
    intent = ActionIntent(
        action_type="CREATE_DRIVE_FOLDER",
        target={"type": "provider", "name": "google_workspace_drive"},
        payload={"name": "KAIROS_QG_C31_AMBIGUOUS_TEST", "parent_id": parent_folder_id},
        source_decision_id=decision_id
    )
    request = ExecutionRequest(
        request_id=str(uuid.uuid4()),
        decision_id=decision_id,
        action_intent=intent
    )
    
    print("\n[1] Lanzando petición hacia el motor. El simulador cortará la red en el intento 1...")
    record = automation_engine.execute(request)
    
    print("\n[2] Verificando historial de recuperación del ExecutionEngine...")
    
    print(f"  Estado Final: {record.status}")
    print(f"  Número total de intentos: {len(record.attempts)}")
    
    for i, att in enumerate(record.attempts):
        print(f"    Intento {i+1} -> Status: {att.status}, Error: {att.error_code}, Reference: {att.provider_reference}")
        
    if record.status.name == "SUCCEEDED" and len(record.attempts) == 2:
        if record.attempts[0].status == "FAILED" and record.attempts[0].error_code == "AMBIGUOUS_OUTCOME":
            if record.attempts[1].status == "SUCCESS" and record.attempts[1].provider_reference == "recovered-via-idempotency":
                print("\n[OK] QG-C31 PASSED: El sistema recuperó impecablemente un resultado ambiguo asumiendo la ejecución como exitosa (Idempotency Recovery).")
                print(f"POR FAVOR: Ve a Google Drive y elimina manualmente la carpeta 'KAIROS_QG_C31_AMBIGUOUS_TEST' (ID: {record.provider_operation_id})")
                sys.exit(0)
                
    print("\n[ERROR] QG-C31 FAILED: La recuperación no ocurrió como se esperaba.")
    sys.exit(1)

if __name__ == "__main__":
    run_qg_c31()
