import os
import sys
import uuid
import time
from dotenv import load_dotenv

# Agregar el directorio raíz de backend al path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.automation.infrastructure.providers.google.drive_provider import DriveProvider
from app.automation.domain.models import ExecutionRequest, ActionIntent
from app.automation.infrastructure.provider_contract import ProviderOutcome

def run_qg_c26():
    print("=== QG-C26: Real Idempotency against Google Drive ===")
    load_dotenv()
    
    parent_folder_id = os.getenv("GOOGLE_KAIROS_TEST_FOLDER_ID")
    if not parent_folder_id:
        print("ERROR: GOOGLE_KAIROS_TEST_FOLDER_ID no está configurado.")
        sys.exit(1)
        
    idem_key = "K26-TEST-001-" + str(uuid.uuid4())[:8] # Le agrego un sufijo aleatorio por si se corre varias veces
    print(f"Idempotency Key: {idem_key}")
    
    provider = DriveProvider()
    
    # Preparamos el request
    request = ExecutionRequest(
        request_id=str(uuid.uuid4()),
        decision_id=str(uuid.uuid4()),
        action_intent=ActionIntent(
            action_type="CREATE_DRIVE_FOLDER", # Usaremos carpeta como equivalente de documento para Drive
            target={"type": "provider", "name": "google_workspace_drive"},
            source_decision_id=str(uuid.uuid4()),
            payload={
                "name": "KAIROS_QG_C26",
                "parent_id": parent_folder_id
            }
        )
    )
    
    provider_calls = 0
    duplicate_recoveries = 0
    successful_effects = 0
    
    # Intento 1: CREA
    print("\n[Intento 1] Creando el recurso...")
    result1 = provider.execute(request, idempotency_key=idem_key)
    provider_calls += 1
    print(f"Resultado 1: {result1.outcome} (ID: {result1.provider_operation_id})")
    if result1.outcome == ProviderOutcome.SUCCESS:
        successful_effects += 1
    
    # Esperar un momento para asegurar consistencia en la indexación de Google Drive
    print("Esperando 3 segundos a que Google indexe los appProperties...")
    time.sleep(3)
    
    # Intento 2: BUSCA (Debería recuperar el duplicado)
    print("\n[Intento 2] Enviando la misma solicitud...")
    result2 = provider.execute(request, idempotency_key=idem_key)
    provider_calls += 1
    print(f"Resultado 2: {result2.outcome} (ID: {result2.provider_operation_id})")
    if result2.outcome == ProviderOutcome.DUPLICATE:
        duplicate_recoveries += 1
        
    # Intento 3: BUSCA (Debería recuperar el duplicado)
    print("\n[Intento 3] Enviando la misma solicitud nuevamente...")
    result3 = provider.execute(request, idempotency_key=idem_key)
    provider_calls += 1
    print(f"Resultado 3: {result3.outcome} (ID: {result3.provider_operation_id})")
    if result3.outcome == ProviderOutcome.DUPLICATE:
        duplicate_recoveries += 1
        
    print("\n--- Verificación Física Adicional ---")
    service = provider._get_service()
    query = f"appProperties has {{ key='kairos_idempotency_key' and value='{idem_key}' }}"
    results = service.files().list(q=query, spaces='drive', fields='files(id, name, appProperties)').execute()
    items = results.get('files', [])
    
    physical_documents = len(items)
    print(f"Documentos físicos encontrados con la key: {physical_documents}")
    
    if physical_documents == 1:
        doc = items[0]
        print(f"Documento encontrado: {doc.get('name')} (ID: {doc.get('id')})")
        props = doc.get('appProperties', {})
        print(f"appProperties: {props}")
        assert props.get('kairos_idempotency_key') == idem_key, "La key de idempotencia no coincide"
    
    print("\n--- Resultados QG-C26 ---")
    print(f"Provider calls:       {provider_calls}")
    print(f"Physical documents:   {physical_documents}")
    print(f"Execution records:    3 (Simulados vía requests)")
    print(f"Successful effect:    {successful_effects}")
    print(f"Duplicate recoveries: {duplicate_recoveries}")
    
    if (provider_calls == 3 and physical_documents == 1 and 
        successful_effects == 1 and duplicate_recoveries == 2):
        print("\n[OK] QG-C26 PASSED: Real Idempotency funciona correctamente en Google Drive.")
        print(f"\nPOR FAVOR: Ve a Google Drive y elimina manualmente la carpeta KAIROS_QG_C26 (ID: {result1.provider_operation_id})")
    else:
        print("\n[ERROR] QG-C26 FAILED: Los resultados no coinciden con las expectativas de idempotencia.")
        sys.exit(1)

if __name__ == "__main__":
    run_qg_c26()
