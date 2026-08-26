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
        service_account_info_str = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
        if not service_account_info_str:
            raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_JSON environment variable is not set. Execution cannot proceed.")
            
        try:
            # We strictly parse it from memory
            info = json.loads(service_account_info_str)
            creds = service_account.Credentials.from_service_account_info(
                info, scopes=WorkspaceAuth.SCOPES
            )
            return creds
        except Exception as e:
            raise RuntimeError(f"Failed to initialize Service Account credentials: {str(e)}")
