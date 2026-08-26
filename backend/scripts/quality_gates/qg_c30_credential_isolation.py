import os
import sys

# Agregar el directorio raíz de backend al path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from app.automation.infrastructure.providers.google.workspace_auth import WorkspaceAuth

def check_no_leaked_credentials():
    print("  Escaneando el repositorio en busca de credenciales fugadas...")
    
    # Subir hasta MVP_Workspace
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    
    # Archivos a ignorar en el escaneo
    ignore_dirs = ['secrets', 'node_modules', '.venv', '__pycache__', '.git', 'venv', 'env']
    
    suspicious_patterns = ['"type": "service_account"', 'private_key', 'client_email']
    leaks_found = []
    
    for root, dirs, files in os.walk(root_dir):
        # Excluir directorios ignorados modificando la lista in-place
        dirs[:] = [d for d in dirs if d not in ignore_dirs]
        
        for file in files:
            if file.endswith('.json') or file.endswith('.env'):
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                        for pattern in suspicious_patterns:
                            if pattern in content:
                                leaks_found.append(filepath)
                                break
                except Exception as e:
                    pass
                    
    if leaks_found:
        print("  [ERROR] Se encontraron posibles credenciales fugadas en:")
        for leak in leaks_found:
            print(f"    - {leak}")
        return False
    else:
        print("  [OK] No se encontraron credenciales en el código fuente (excluyendo /secrets).")
        return True
        
def check_workspace_auth_safety():
    print("\n  Verificando el comportamiento de WorkspaceAuth sin credenciales...")
    
    # Guardamos los valores originales
    original_file = os.environ.get("GOOGLE_SERVICE_ACCOUNT_FILE")
    original_json = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    
    # Eliminamos las variables
    if "GOOGLE_SERVICE_ACCOUNT_FILE" in os.environ:
        del os.environ["GOOGLE_SERVICE_ACCOUNT_FILE"]
    if "GOOGLE_SERVICE_ACCOUNT_JSON" in os.environ:
        del os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]
        
    try:
        WorkspaceAuth.get_credentials()
        print("  [ERROR] WorkspaceAuth.get_credentials() no falló a pesar de no tener variables de entorno.")
        return False
    except RuntimeError as e:
        msg = str(e)
        if "private_key" in msg.lower() or "secret" in msg.lower():
            print(f"  [ERROR] WorkspaceAuth filtró información sensible en el mensaje de error: {msg}")
            return False
        print("  [OK] WorkspaceAuth falló de manera segura sin filtrar credenciales.")
        print(f"       Mensaje interceptado: '{msg}'")
    finally:
        # Restaurar
        if original_file:
            os.environ["GOOGLE_SERVICE_ACCOUNT_FILE"] = original_file
        if original_json:
            os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"] = original_json
            
    return True

def run_qg_c30():
    print("=== QG-C30: Credential Isolation ===")
    
    pass1 = check_no_leaked_credentials()
    pass2 = check_workspace_auth_safety()
    
    if pass1 and pass2:
        print("\n[OK] QG-C30 PASSED: Aislamiento de credenciales validado exitosamente.")
    else:
        print("\n[ERROR] QG-C30 FAILED: Problemas de seguridad detectados.")
        sys.exit(1)

if __name__ == "__main__":
    run_qg_c30()
