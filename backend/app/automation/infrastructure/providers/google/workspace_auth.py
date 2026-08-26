import os
import json
from google.oauth2 import service_account

class WorkspaceAuth:
    """
    Handles authentication to Google Workspace via Service Account.
    Respects QG-C30: Credential Isolation (reads from ENV, never logs).
    """
    
    SCOPES = [
        'https://www.googleapis.com/auth/drive',
        'https://www.googleapis.com/auth/documents'
    ]
    
    @staticmethod
    def get_credentials():
        service_account_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
        service_account_info_str = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
        
        try:
            if service_account_file:
                # Cargar desde archivo físico
                creds = service_account.Credentials.from_service_account_file(
                    service_account_file, scopes=WorkspaceAuth.SCOPES
                )
                return creds
            elif service_account_info_str:
                # Cargar desde string JSON en memoria
                info = json.loads(service_account_info_str)
                creds = service_account.Credentials.from_service_account_info(
                    info, scopes=WorkspaceAuth.SCOPES
                )
                return creds
            else:
                raise RuntimeError("Ni GOOGLE_SERVICE_ACCOUNT_FILE ni GOOGLE_SERVICE_ACCOUNT_JSON están configurados.")
        except Exception as e:
            raise RuntimeError(f"Failed to initialize Service Account credentials: {str(e)}")
