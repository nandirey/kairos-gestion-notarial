from typing import Dict, Any

class MockDriveProvider:
    """
    Mock Drive Provider that supports simulating complex distributed systems failures.
    We inject behavior via the target dict for testing purposes.
    """
    def __init__(self):
        # State simulating the remote provider
        self.created_documents = {}
        
    def handle_create_document(self, intent, idempotency_key: str) -> Dict[str, Any]:
        """
        Implementation of ADR-C2-06.
        The Provider natively accepts KAIROS's idempotency key.
        """
        
        # Read test directives from the target block (for test simulation)
        simulate_error = intent.target.get("simulate_error")
        
        if idempotency_key in self.created_documents:
            # We already created this document. Native provider idempotency protects us.
            raise Exception("DUPLICATE")
            
        if simulate_error == "UNAUTHORIZED":
            raise Exception("UNAUTHORIZED")
            
        if simulate_error == "RATE_LIMIT":
            # State mutation to eventually succeed could happen here for advanced tests
            raise Exception("RATE_LIMIT")
            
        if simulate_error == "NETWORK_TIMEOUT":
            raise Exception("NETWORK_TIMEOUT")
            
        if simulate_error == "TIMEOUT_AFTER_SIDE_EFFECT":
            # The nightmare scenario QG-C21
            self.created_documents[idempotency_key] = {
                "file_id": "doc_9999",
                "template": intent.payload.get("template")
            }
            raise Exception("TIMEOUT_AFTER_SIDE_EFFECT")

        # Standard Success
        doc_id = f"doc_drive_{idempotency_key[:8]}"
        self.created_documents[idempotency_key] = {
            "file_id": doc_id,
            "template": intent.payload.get("template")
        }
        
        return {
            "provider": "MockGoogleDrive",
            "provider_reference": doc_id,
            "status": "CREATED"
        }
