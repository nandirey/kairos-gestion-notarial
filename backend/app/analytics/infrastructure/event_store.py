import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.analytics.domain.events import DomainEvent

class EventStore:
    """
    Servicio encargado de registrar eventos de dominio en la misma transacción (Outbox Pattern)
    para que luego Analytics (Projection Worker) los asimile.
    """
    
    @staticmethod
    def record_event(
        db: Session,
        event_type: str,
        aggregate_type: str,
        aggregate_id: str,
        payload: Dict[str, Any],
        aggregate_version: int = 1,
        user_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        causation_id: Optional[str] = None,
        tenant_id: Optional[str] = None,
        source: str = "application",
        event_version: int = 1,
        schema_version: int = 1
    ) -> DomainEvent:
        """
        Registra un evento estructurado.
        IMPORTANTE: No hace db.commit(). Espera que el servicio de aplicación
        llamante haga el commit de todo el bloque transaccional para asegurar atomicidad.
        """
        event = DomainEvent(
            event_id=str(uuid.uuid4()),
            event_type=event_type,
            event_version=event_version,
            aggregate_type=aggregate_type,
            aggregate_id=str(aggregate_id),
            aggregate_version=aggregate_version,
            user_id=str(user_id) if user_id else None,
            occurred_at=datetime.now(timezone.utc),
            payload=payload,
            correlation_id=str(correlation_id) if correlation_id else None,
            causation_id=str(causation_id) if causation_id else None,
            tenant_id=str(tenant_id) if tenant_id else None,
            source=source,
            schema_version=schema_version,
            processing_status="PENDING",
            processing_attempts=0
        )
        
        db.add(event)
        return event
