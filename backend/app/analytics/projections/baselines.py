import uuid
from sqlalchemy import Column, String, Float, DateTime, Integer, JSON
from app.models.base import Base
from datetime import datetime, UTC

class AnalyticsBaseline(Base):
    """
    Stores baseline metrics calculated for anomaly detection and forecasting.
    A baseline represents the 'normal' behavior of a metric for a specific dimension.
    """
    __tablename__ = "analytics_baselines"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    metric_name = Column(String, index=True, nullable=False)
    dimension_key = Column(String, index=True, nullable=False) # e.g. "workflow_type=COMPRAVENTA"
    
    # Statistical properties
    average = Column(Float, nullable=False)
    std_dev = Column(Float, nullable=False)
    p50 = Column(Float, nullable=True)
    p90 = Column(Float, nullable=True)
    
    # Metadata
    sample_size = Column(Integer, nullable=False)
    calculated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)
    valid_until = Column(DateTime(timezone=True), nullable=True)
    
    # Store raw data for trend detection / linear regression
    last_data_points = Column(JSON, nullable=True) # array of recent values
