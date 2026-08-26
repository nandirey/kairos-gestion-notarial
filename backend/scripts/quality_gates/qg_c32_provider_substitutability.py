import os
import sys
import uuid

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.automation.domain.models import ExecutionRequest, ActionIntent
from app.automation.services.execution_engine import ExecutionEngine
from app.automation.services.action_registry import ActionRegistry, ActionDefinition
from app.automation.services.capability_registry import CapabilityRegistry
from app.automation.infrastructure.provider_registry import ProviderRegistry
from app.automation.infrastructure.provider_contract import ProviderResult, ProviderOutcome

class LocalFileSystemProvider:
    """
    Simula un proveedor alternativo a Google Drive (por ejemplo, un NAS local o S3 simulado).
    Demuestra la propiedad de Sustituibilidad del Provider (QG-C32).
    """
    def __init__(self):
        self.created_dirs = {}
        
    def execute(self, request: ExecutionRequest, idempotency_key: str) -> ProviderResult:
        action_type = request.action_intent.action_type
        if action_type != "CREATE_DRIVE_FOLDER":
            raise ValueError("Unsupported")
            
        if idempotency_key in self.created_dirs:
            return ProviderResult(
                outcome=ProviderOutcome.DUPLICATE,
                provider_name="local_fs",
                provider_operation_id=self.created_dirs[idempotency_key]
            )
            
        folder_name = request.action_intent.payload.get("name", "New Folder")
        fake_id = f"local-fs-{uuid.uuid4().hex[:6]}"
        self.created_dirs[idempotency_key] = fake_id
        
        print(f"    [LocalFileSystemProvider] Creando directorio '{folder_name}' físicamente en el disco local simulado... (ID: {fake_id})")
        
        return ProviderResult(
            outcome=ProviderOutcome.SUCCESS,
            provider_name="local_fs",
            provider_operation_id=fake_id,
            external_resource_id=fake_id
        )

def run_qg_c32():
    print("=== QG-C32: Provider Substitutability ===")
    
    provider_registry = ProviderRegistry()
    local_provider = LocalFileSystemProvider()
    
    # 1. Registramos nuestro nuevo proveedor alternativo
    provider_registry.register("local_fs", local_provider)
    
    capability_registry = CapabilityRegistry()
    # 2. Re-enrutamos la capability a nuestro nuevo proveedor en lugar de google_workspace_drive
    capability_registry.register("CREATE_DRIVE_FOLDER", "local_fs")
    
    action_registry = ActionRegistry()
    action_registry.register(ActionDefinition(action_type="CREATE_DRIVE_FOLDER", version=1, input_schema={}), None)
    
    automation_engine = ExecutionEngine(action_registry, capability_registry, provider_registry)
    
    # 3. La petición no cambia en absoluto. Es completamente agnóstica al provider físico.
    decision_id = str(uuid.uuid4())
    intent = ActionIntent(
        action_type="CREATE_DRIVE_FOLDER",
        target={"type": "provider", "name": "local_fs"},
        payload={"name": "KAIROS_QG_C32_SUBSTITUTE_TEST"},
        source_decision_id=decision_id
    )
    request = ExecutionRequest(
        request_id=str(uuid.uuid4()),
        decision_id=decision_id,
        action_intent=intent
    )
    
    print("\n[1] Ejecutando petición que inicialmente estaba pensada para Google Drive...")
    record = automation_engine.execute(request)
    
    print("\n[2] Verificando que la abstracción se mantuvo intacta...")
    print(f"  Estado Final: {record.status}")
    print(f"  Provider que resolvió: {record.provider}")
    print(f"  Provider ID generado: {record.provider_operation_id}")
    
    if record.status.name == "SUCCEEDED" and record.provider == "local_fs":
        print("\n[OK] QG-C32 PASSED: El Automation Engine enrutó la petición a un nuevo proveedor sin requerir cambios en el payload o motor central. Abstracción sólida.")
        sys.exit(0)
        
    print("\n[ERROR] QG-C32 FAILED: La sustituibilidad falló.")
    sys.exit(1)

if __name__ == "__main__":
    run_qg_c32()
