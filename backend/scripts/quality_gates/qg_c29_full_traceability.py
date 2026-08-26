import os
import sys
import uuid
import time
from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.automation.infrastructure.providers.google.drive_provider import DriveProvider
from app.automation.infrastructure.providers.google.workspace_auth import WorkspaceAuth
from app.automation.domain.models import ExecutionRequest, ActionIntent
from app.automation.services.execution_engine import ExecutionEngine
from app.automation.services.action_registry import ActionRegistry, ActionDefinition
from app.automation.services.capability_registry import CapabilityRegistry
from app.automation.infrastructure.provider_registry import ProviderRegistry
from googleapiclient.discovery import build

def run_qg_c29():
    print("=== QG-C29: Full Traceability ===")
    load_dotenv()
    
    parent_folder_id = os.getenv("GOOGLE_KAIROS_TEST_FOLDER_ID")
    if not parent_folder_id:
        print("ERROR: GOOGLE_KAIROS_TEST_FOLDER_ID no está configurado.")
        sys.exit(1)
        
    print("\n[1] Setup E2E KAIROS...")
    provider_registry = ProviderRegistry()
    drive_provider = DriveProvider()
    provider_registry.register("google_workspace_drive", drive_provider)
    
    capability_registry = CapabilityRegistry()
    capability_registry.register("CREATE_DRIVE_FOLDER", "google_workspace_drive")
    
    action_registry = ActionRegistry()
    action_registry.register(ActionDefinition(action_type="CREATE_DRIVE_FOLDER", version=1, input_schema={}), None)
    
    automation_engine = ExecutionEngine(action_registry, capability_registry, provider_registry)
    
    # KAIROS IDs
    decision_id = str(uuid.uuid4())
    request_id = str(uuid.uuid4())
    
    print("\n[2] Ejecutando petición de automatización...")
    intent = ActionIntent(
        action_type="CREATE_DRIVE_FOLDER",
        target={"type": "provider", "name": "google_workspace_drive"},
        payload={"name": "KAIROS_QG_C29_TRACEABILITY", "parent_id": parent_folder_id},
        source_decision_id=decision_id
    )
    request = ExecutionRequest(
        request_id=request_id,
        decision_id=decision_id,
        action_intent=intent
    )
    
    record = automation_engine.execute(request)
    if record.status.name != "SUCCEEDED":
        print(f"FAILED: La ejecución no fue exitosa. Estado: {record.status}")
        sys.exit(1)
        
    provider_op_id = record.provider_operation_id
    expected_idem_key = intent.generate_idempotency_key()
    
    print(f"  Execution Record SUCCEEDED.")
    print(f"  - Request ID: {request_id}")
    print(f"  - Decision ID: {decision_id}")
    print(f"  - Idempotency Key: {expected_idem_key}")
    print(f"  - Provider Operation ID: {provider_op_id}")
    
    print("\n[3] Verificando Trazabilidad Física en Google Drive...")
    # Acceso "Out-of-band" usando la API directamente
    creds = WorkspaceAuth.get_credentials()
    service = build('drive', 'v3', credentials=creds, cache_discovery=False)
    
    # Query exact properties
    try:
        folder = service.files().get(
            fileId=provider_op_id,
            fields="id, name, appProperties"
        ).execute()
        
        app_props = folder.get("appProperties", {})
        print(f"  Propiedades físicas leídas de Google:")
        print(f"  {app_props}")
        
        # Aserciones
        assert app_props.get("kairos_request_id") == request_id, "Falta o no coincide request_id"
        assert app_props.get("kairos_execution_id") == decision_id, "Falta o no coincide decision_id"
        assert app_props.get("kairos_idempotency_key") == expected_idem_key, "Falta o no coincide idempotency_key"
        
        print("\n[OK] QG-C29 PASSED: Trazabilidad física verificada. El Operation ID se mapea 1:1 con propiedades KAIROS insertadas criptográficamente.")
        print(f"POR FAVOR: Ve a Google Drive y elimina manualmente la carpeta 'KAIROS_QG_C29_TRACEABILITY' (ID: {provider_op_id})")
        
    except Exception as e:
        print(f"\n[ERROR] Falla en aserciones de trazabilidad: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    run_qg_c29()
