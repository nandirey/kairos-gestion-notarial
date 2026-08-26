from typing import Dict, Any, Callable
from pydantic import BaseModel

class ActionDefinition(BaseModel):
    action_type: str
    version: int
    input_schema: Dict[str, Any]
    idempotency_required: bool = True
    retry_policy: str = "DEFAULT"

class ActionRegistry:
    def __init__(self):
        self._definitions: Dict[str, ActionDefinition] = {}
        self._handlers: Dict[str, Callable] = {}
        
    def register(self, definition: ActionDefinition, handler: Callable):
        self._definitions[definition.action_type] = definition
        self._handlers[definition.action_type] = handler
        
    def get_definition(self, action_type: str) -> ActionDefinition:
        if action_type not in self._definitions:
            raise ValueError(f"Unknown action_type: {action_type}")
        return self._definitions[action_type]
        
    def get_handler(self, action_type: str) -> Callable:
        if action_type not in self._handlers:
            raise ValueError(f"No handler for action_type: {action_type}")
        return self._handlers[action_type]
