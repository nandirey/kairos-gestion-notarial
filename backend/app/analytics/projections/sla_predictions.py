import uuid
from sqlalchemy import Column, String, Float, DateTime, Integer
from app.models.base import Base
from datetime import datetime, UTC

class AnalyticsSlaPrediction(Base):
    """
    Prediction Snapshot (B4.1)
    Records the evolution of SLA predictions for a workflow instance over time.
    """
    __tablename__ = "analytics_sla_predictions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    workflow_id = Column(String(36), index=True, nullable=False)
    workflow_type = Column(String, nullable=False)
    
    # Snapshot timing
    snapshot_date = Column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)
    
    # Current progress
    tasks_completed = Column(Integer, nullable=False, default=0)
    tasks_total = Column(Integer, nullable=False)
    elapsed_hours = Column(Float, nullable=False, default=0.0)
    
    # Prediction
    predicted_remaining_hours = Column(Float, nullable=False)
    predicted_total_hours = Column(Float, nullable=False)
    target_sla_hours = Column(Float, nullable=False)
    
    # Confidence and Signals
    confidence_level = Column(String, nullable=False) # INSUFFICIENT_DATA, LOW, MEDIUM, HIGH
    risk_signal = Column(String, nullable=False) # AT_RISK, ON_TRACK, EXCEEDED
    velocity_method = Column(String, nullable=False) # e.g. 'v1=simple_average'
