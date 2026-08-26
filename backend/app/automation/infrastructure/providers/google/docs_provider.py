from typing import Dict, Any
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from .workspace_auth import WorkspaceAuth
from .drive_provider import DriveProvider, ErrorTranslator
from ...provider_contract import ProviderAdapter, ProviderOutcome, ProviderResult
from ....domain.models import ExecutionRequest

class DocsProvider:
    def __init__(self, drive_provider: DriveProvider):
        self._service = None
        self._drive = drive_provider
        
    def _get_service(self):
        if not self._service:
            creds = WorkspaceAuth.get_credentials()
            self._service = build('docs', 'v1', credentials=creds, cache_discovery=False)
        return self._service
        
    def execute(self, request: ExecutionRequest, idempotency_key: str) -> ProviderResult:
        """
        Creates a document, optionally from a template, and fills variables.
        Resolves Resource Binding if provided.
        """
        try:
            # 1. Idempotency Check via Drive API
            existing_id = self._drive._find_by_idempotency_key(idempotency_key)
            if existing_id:
                return ProviderResult(
                    outcome=ProviderOutcome.DUPLICATE,
                    provider_name="google_workspace_docs",
                    provider_operation_id=existing_id,
                    external_resource_id=existing_id
                )
                
            docs_service = self._get_service()
            drive_service = self._drive._get_service()
            
            title = request.action_intent.payload.get("title", "Generated Document")
            template_id = request.action_intent.payload.get("template_id")
            variables = request.action_intent.payload.get("variables", {})
            
            # Resource Binding Resolution
            # If the action intent specifies a resource binding, we would resolve it here.
            # For MVP, we assume binding resolves to a parent_folder_id passed in payload or resource.
            parent_id = None
            if request.action_intent.resource:
                if request.action_intent.resource.get("type") == "google_drive_folder":
                    # MOCK RESOLUTION for C2.1
                    # In a real system, we'd query the DB: db.get_expediente(id).folder_id
                    parent_id = request.action_intent.resource.get("resolved_id")
            
            # 2. Create or Copy
            if template_id:
                # Copy template
                body = {
                    'name': title,
                    'appProperties': {
                        'kairos_idempotency_key': idempotency_key,
                        'kairos_request_id': request.request_id,
                        'kairos_execution_id': request.decision_id
                    }
                }
                if parent_id:
                    body['parents'] = [parent_id]
                file = drive_service.files().copy(fileId=template_id, body=body).execute()
                doc_id = file.get('id')
                
                # 3. Replace Variables
                if variables:
                    requests = []
                    for key, value in variables.items():
                        requests.append({
                            'replaceAllText': {
                                'containsText': {
                                    'text': f"{{{{{key}}}}}",
                                    'matchCase': True
                                },
                                'replaceText': str(value)
                            }
                        })
                    if requests:
                        docs_service.documents().batchUpdate(documentId=doc_id, body={'requests': requests}).execute()
            else:
                # Blank document
                doc = docs_service.documents().create(body={'title': title}).execute()
                doc_id = doc.get('documentId')
                
                # We must update the metadata via Drive API since Docs API doesn't support custom properties on creation
                metadata = {
                    'appProperties': {
                        'kairos_idempotency_key': idempotency_key,
                        'kairos_request_id': request.request_id,
                        'kairos_execution_id': request.decision_id
                    }
                }
                if parent_id:
                    # Move to parent folder (Requires get+update parents in drive api v3)
                    file = drive_service.files().get(fileId=doc_id, fields='parents').execute()
                    previous_parents = ",".join(file.get('parents', []))
                    drive_service.files().update(
                        fileId=doc_id,
                        addParents=parent_id,
                        removeParents=previous_parents,
                        body=metadata,
                        fields='id, parents'
                    ).execute()
                else:
                    drive_service.files().update(fileId=doc_id, body=metadata).execute()

            return ProviderResult(
                outcome=ProviderOutcome.SUCCESS,
                provider_name="google_workspace_docs",
                provider_operation_id=doc_id,
                external_resource_id=doc_id
            )
            
        except HttpError as e:
            return ProviderResult(
                outcome=ErrorTranslator.translate(e),
                provider_name="google_workspace_docs",
                provider_operation_id=None,
                error_message=str(e)
            )
        except Exception as e:
            if "timeout" in str(e).lower() or "connection" in str(e).lower():
                return ProviderResult(
                    outcome=ProviderOutcome.AMBIGUOUS_OUTCOME,
                    provider_name="google_workspace_docs",
                    provider_operation_id=None,
                    error_message=str(e)
                )
            return ProviderResult(
                outcome=ProviderOutcome.TERMINAL_FAILURE,
                provider_name="google_workspace_docs",
                provider_operation_id=None,
                error_message=str(e)
            )
