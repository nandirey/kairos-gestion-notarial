from sqlalchemy import Column, String, Integer, DateTime, JSON, Text
from sqlalchemy.sql import func
from app.models.base import Base

class DomainEvent(Base):
    """
    Event Store / Outbox Pattern Table
    Almacena los eventos de dominio de forma inmutable para luego ser
    procesados por el Analytics Projection Worker.
    """
    __tablename__ = "domain_events"
    
    event_id = Column(String(36), primary_key=True)
    event_type = Column(String(100), nullable=False)
    event_version = Column(Integer, default=1, nullable=False)
    
    aggregate_type = Column(String(100), nullable=False)
    aggregate_id = Column(String(36), nullable=False)
    aggregate_version = Column(Integer, default=1, nullable=False)
    
    user_id = Column(String(36), nullable=True) # User who triggered the event
    
    occurred_at = Column(DateTime, nullable=False)
    recorded_at = Column(DateTime, server_default=func.now(), nullable=False)
    
    payload = Column(JSON, nullable=False)
    
    correlation_id = Column(String(36), nullable=True)
    causation_id = Column(String(36), nullable=True)
    tenant_id = Column(String(36), nullable=True)
    
    source = Column(String(50), default="application", nullable=False)
    schema_version = Column(Integer, default=1, nullable=False)
    
    processed_at = Column(DateTime, nullable=True)
    processing_status = Column(String(20), default="PENDING", nullable=False) # PENDING, PROCESSING, PROCESSED, FAILED
    processing_attempts = Column(Integer, default=0, nullable=False)
    last_error = Column(Text, nullable=True)
