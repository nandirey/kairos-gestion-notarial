from typing import Dict, Any
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from .workspace_auth import WorkspaceAuth
from ...provider_contract import ProviderAdapter, ProviderOutcome, ProviderResult
from ....domain.models import ExecutionRequest

class ErrorTranslator:
    @staticmethod
    def translate(e: HttpError) -> str:
        if e.resp.status in [429, 500, 502, 503, 504]:
            return ProviderOutcome.RETRYABLE_FAILURE
        elif e.resp.status in [400, 401, 403, 404]:
            return ProviderOutcome.TERMINAL_FAILURE
        return ProviderOutcome.TERMINAL_FAILURE

class DriveProvider:
    def __init__(self):
        self._service = None
        
    def _get_service(self):
        if not self._service:
            creds = WorkspaceAuth.get_credentials()
            self._service = build('drive', 'v3', credentials=creds, cache_discovery=False)
        return self._service
        
    def _find_by_idempotency_key(self, idem_key: str) -> str:
        """
        Queries Drive for a file with the specific custom property.
        """
        service = self._get_service()
        query = f"appProperties has {{ key='kairos_idempotency_key' and value='{idem_key}' }}"
        try:
            results = service.files().list(q=query, spaces='drive', fields='files(id, name)').execute()
            items = results.get('files', [])
            if items:
                return items[0]['id']
            return None
        except HttpError as e:
            # If search fails, we must bubble it up as a failure so we don't risk duplicate creation
            raise RuntimeError(f"Failed to lookup idempotency key: {ErrorTranslator.translate(e)}")

    def execute(self, request: ExecutionRequest, idempotency_key: str) -> ProviderResult:
        # Resolve capability
        action_type = request.action_intent.action_type
        # MVP: currently only handling folder creation here
        if action_type != "CREATE_DRIVE_FOLDER":
            raise ValueError(f"DriveProvider does not support action {action_type}")
            
        try:
            service = self._get_service()
            
            # 1. Check Idempotency
            existing_id = self._find_by_idempotency_key(idempotency_key)
            if existing_id:
                return ProviderResult(
                    outcome=ProviderOutcome.DUPLICATE,
                    provider_name="google_workspace_drive",
                    provider_operation_id=existing_id,
                    external_resource_id=existing_id
                )
                
            # 2. Extract Data
            folder_name = request.action_intent.payload.get("name", "New Folder")
            parent_id = request.action_intent.payload.get("parent_id")
            
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder',
                'appProperties': {
                    'kairos_idempotency_key': idempotency_key,
                    'kairos_request_id': request.request_id,
                    'kairos_execution_id': request.decision_id
                }
            }
            
            if parent_id:
                file_metadata['parents'] = [parent_id]
                
            # 3. Create
            # A timeout here could trigger AMBIGUOUS_OUTCOME in the caller if the network drops,
            # but googleapiclient might surface it as a socket.timeout. We'll catch HttpError first.
            folder = service.files().create(body=file_metadata, fields='id').execute()
            
            return ProviderResult(
                outcome=ProviderOutcome.SUCCESS,
                provider_name="google_workspace_drive",
                provider_operation_id=folder.get('id'),
                external_resource_id=folder.get('id')
            )
            
        except HttpError as e:
            return ProviderResult(
                outcome=ErrorTranslator.translate(e),
                provider_name="google_workspace_drive",
                provider_operation_id=None,
                error_message=str(e)
            )
        except Exception as e:
            # Catch timeouts and ambiguous network errors
            if "timeout" in str(e).lower() or "connection" in str(e).lower():
                return ProviderResult(
                    outcome=ProviderOutcome.AMBIGUOUS_OUTCOME,
                    provider_name="google_workspace_drive",
                    provider_operation_id=None,
                    error_message=str(e)
                )
            return ProviderResult(
                outcome=ProviderOutcome.TERMINAL_FAILURE,
                provider_name="google_workspace_drive",
                provider_operation_id=None,
                error_message=str(e)
            )
