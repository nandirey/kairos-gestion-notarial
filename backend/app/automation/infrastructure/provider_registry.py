from typing import Dict, Callable
from .provider_contract import ProviderAdapter, ProviderOutcome, ProviderResult

class ProviderRegistry:
    def __init__(self):
        # Maps Capability (e.g. document.create) to a ProviderAdapter
        self._capability_handlers: Dict[str, ProviderAdapter] = {}
        
    def register(self, capability: str, provider: ProviderAdapter):
        self._capability_handlers[capability] = provider
        
    def get_provider(self, capability: str) -> ProviderAdapter:
        if capability not in self._capability_handlers:
            raise ValueError(f"No provider registered for capability: {capability}")
        return self._capability_handlers[capability]
