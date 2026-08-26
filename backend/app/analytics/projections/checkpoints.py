from sqlalchemy import Column, String, Integer, DateTime, UniqueConstraint
from sqlalchemy.sql import func
from app.models.base import Base

class ProjectionCheckpoint(Base):
    """
    Registra qué evento ya fue procesado por qué proyección.
    Garantiza la idempotencia del Projection Worker.
    """
    __tablename__ = "projection_checkpoints"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    projection_name = Column(String(100), nullable=False)
    event_id = Column(String(36), nullable=False)
    processed_at = Column(DateTime, server_default=func.now(), nullable=False)
    
    __table_args__ = (
        UniqueConstraint('projection_name', 'event_id', name='uq_projection_event'),
    )
