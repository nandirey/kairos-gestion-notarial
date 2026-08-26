import os
import sys
import unittest
from unittest.mock import MagicMock, patch

# Agregar el directorio raíz de backend al path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.automation.infrastructure.providers.google.drive_provider import DriveProvider, ErrorTranslator
from app.automation.infrastructure.provider_contract import ProviderOutcome
from app.automation.domain.models import ExecutionRequest, ActionIntent
from googleapiclient.errors import HttpError

# Construir un mock HttpError
def create_http_error(status_code: int, reason: str = "Mock Error"):
    resp = MagicMock()
    resp.status = status_code
    resp.reason = reason
    # HttpError constructor expects (resp, content)
    return HttpError(resp, b"Mock Content")

class TestQGC27FailureTranslation(unittest.TestCase):
    
    def setUp(self):
        self.provider = DriveProvider()
        # Mockeamos _get_service para evitar autenticación real
        self.provider._get_service = MagicMock()
        
        self.request = ExecutionRequest(
            request_id="test-req",
            decision_id="test-dec",
            action_intent=ActionIntent(
                action_type="CREATE_DRIVE_FOLDER",
                target={"type": "provider", "name": "google_workspace_drive"},
                source_decision_id="test-dec",
                payload={"name": "Test Folder"}
            )
        )
        self.idem_key = "K27-TEST-KEY"
        
    def test_429_retryable_failure(self):
        # Simulamos un HTTP 429 Too Many Requests
        # Hacemos que _find_by_idempotency_key no falle, sino la creacion
        self.provider._find_by_idempotency_key = MagicMock(return_value=None)
        
        mock_service = self.provider._get_service.return_value
        mock_service.files().create.return_value.execute.side_effect = create_http_error(429)
        
        result = self.provider.execute(self.request, self.idem_key)
        self.assertEqual(result.outcome, ProviderOutcome.RETRYABLE_FAILURE)
        
    def test_401_terminal_failure(self):
        # Simulamos un HTTP 401 Unauthorized
        self.provider._find_by_idempotency_key = MagicMock(return_value=None)
        
        mock_service = self.provider._get_service.return_value
        mock_service.files().create.return_value.execute.side_effect = create_http_error(401)
        
        result = self.provider.execute(self.request, self.idem_key)
        self.assertEqual(result.outcome, ProviderOutcome.TERMINAL_FAILURE)

    def test_timeout_ambiguous_outcome(self):
        # Simulamos un timeout de red
        self.provider._find_by_idempotency_key = MagicMock(return_value=None)
        
        mock_service = self.provider._get_service.return_value
        mock_service.files().create.return_value.execute.side_effect = Exception("Read timeout occurred")
        
        result = self.provider.execute(self.request, self.idem_key)
        self.assertEqual(result.outcome, ProviderOutcome.AMBIGUOUS_OUTCOME)
        
    def test_connection_error_ambiguous_outcome(self):
        # Simulamos un connection reset
        self.provider._find_by_idempotency_key = MagicMock(return_value=None)
        
        mock_service = self.provider._get_service.return_value
        mock_service.files().create.return_value.execute.side_effect = Exception("Connection reset by peer")
        
        result = self.provider.execute(self.request, self.idem_key)
        self.assertEqual(result.outcome, ProviderOutcome.AMBIGUOUS_OUTCOME)
        
    def test_success_translation(self):
        # Simulamos un caso exitoso
        self.provider._find_by_idempotency_key = MagicMock(return_value=None)
        
        mock_service = self.provider._get_service.return_value
        mock_service.files().create.return_value.execute.return_value = {'id': 'mocked_id_123'}
        
        result = self.provider.execute(self.request, self.idem_key)
        self.assertEqual(result.outcome, ProviderOutcome.SUCCESS)
        self.assertEqual(result.provider_operation_id, 'mocked_id_123')

if __name__ == "__main__":
    print("=== QG-C27: Failure Translation ===")
    print("Ejecutando pruebas de traducción de errores usando mocks para evitar impacto en producción...\n")
    unittest.main(verbosity=2)
