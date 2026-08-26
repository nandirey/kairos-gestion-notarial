from typing import Protocol, Callable, List, Any
from pydantic import BaseModel
from datetime import datetime

class DomainEvent(BaseModel):
    event_type: str
    instance_id: str
    expediente_id: str
    timestamp: datetime = datetime.utcnow()
    payload: dict

class EventBus(Protocol):
    def publish(self, event: DomainEvent) -> None:
        ...
        
    def subscribe(self, event_type: str, handler: Callable[[DomainEvent], None]) -> None:
        ...

class LocalEventBus:
    def __init__(self):
        self._handlers = {}

    def publish(self, event: DomainEvent) -> None:
        handlers = self._handlers.get(event.event_type, [])
        for handler in handlers:
            handler(event)

    def subscribe(self, event_type: str, handler: Callable[[DomainEvent], None]) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
