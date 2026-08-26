from typing import Dict

class CapabilityRegistry:
    def __init__(self):
        # Maps ActionType (e.g. CREATE_DOCUMENT) to Capability (e.g. document.create)
        self._action_to_capability: Dict[str, str] = {}
        
    def register(self, action_type: str, capability: str):
        self._action_to_capability[action_type] = capability
        
    def resolve(self, action_type: str) -> str:
        if action_type not in self._action_to_capability:
            raise ValueError(f"No capability mapped for action_type: {action_type}")
        return self._action_to_capability[action_type]
