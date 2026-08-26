import os
import sys
from dotenv import load_dotenv
from googleapiclient.discovery import build

# Agregar el directorio raíz de backend al path para que pueda importar la app
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.automation.infrastructure.providers.google.workspace_auth import WorkspaceAuth

def run_quality_gate():
    print("--- QG-C2.1: Google Auth & Tenant Folder Access ---")
    load_dotenv()
    
    folder_id = os.getenv("GOOGLE_KAIROS_TEST_FOLDER_ID")
    if not folder_id:
        print("ERROR: GOOGLE_KAIROS_TEST_FOLDER_ID no está configurado en .env")
        sys.exit(1)
        
    try:
        print("Obteniendo credenciales de la Service Account...")
        credentials = WorkspaceAuth.get_credentials()
        
        print("Construyendo servicio de Drive...")
        drive = build(
            "drive",
            "v3",
            credentials=credentials,
        )
        
        print(f"Consultando carpeta con ID: {folder_id}...")
        folder = drive.files().get(
            fileId=folder_id,
            fields="id,name,mimeType,owners",
            supportsAllDrives=True,
        ).execute()
        
        print("\n[OK] ACCESO CONFIRMADO")
        print("Detalles de la carpeta:")
        print(f"- ID: {folder.get('id')}")
        print(f"- Nombre: {folder.get('name')}")
        print(f"- Tipo: {folder.get('mimeType')}")
        
        owners = folder.get('owners', [])
        for owner in owners:
            print(f"- Propietario: {owner.get('emailAddress')} (Me: {owner.get('me')})")
            
        print("\nPrueba finalizada exitosamente.")
        
    except Exception as e:
        print(f"\n[ERROR]: Falló la conexión o el acceso a la carpeta.")
        print(f"Detalle: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    run_quality_gate()
