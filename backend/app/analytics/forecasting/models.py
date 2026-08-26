import uuid
from sqlalchemy import Column, String, Float, DateTime, Integer
from app.models.base import Base
from datetime import datetime, UTC

class ForecastDefinition(Base):
    """
    Defines 'what' we want to forecast and 'how' (strategy).
    """
    __tablename__ = "analytics_forecast_definitions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    metric_name = Column(String, index=True, nullable=False)
    dimension = Column(String, index=True, nullable=False)
    horizon_days = Column(Integer, nullable=False)
    strategy = Column(String, nullable=False) # e.g. "linear_trend"
    baseline_period_days = Column(Integer, nullable=False, default=90)
    version = Column(Integer, nullable=False, default=1)
    
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

class ForecastSnapshot(Base):
    """
    Immutable snapshot of what was predicted at a given point in time.
    Only error/actual values are updated when the target_date arrives.
    """
    __tablename__ = "analytics_forecast_snapshots"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    definition_id = Column(String(36), index=True, nullable=False)
    metric_name = Column(String, index=True, nullable=False)
    dimension = Column(String, index=True, nullable=False)
    
    # Timing
    generated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)
    data_cutoff_at = Column(DateTime(timezone=True), nullable=False) # Crucial for QG-B21
    target_date = Column(DateTime(timezone=True), nullable=False)
    horizon_days = Column(Integer, nullable=False)
    
    # Prediction
    predicted_value = Column(Float, nullable=False)
    lower_bound = Column(Float, nullable=True)
    upper_bound = Column(Float, nullable=True)
    currency = Column(String, nullable=True) # Essential for revenue forecasts (QG-B22)
    
    # Methodology
    strategy = Column(String, nullable=False)
    strategy_version = Column(String, nullable=False)
    forecast_version = Column(Integer, nullable=False)
    definition_hash = Column(String, nullable=False)
    
    # Confidence (Qualitative)
    confidence = Column(String, nullable=False) # LOW, MEDIUM, HIGH, INSUFFICIENT_DATA
    
    # Accuracy evaluation
    actual_value = Column(Float, nullable=True)
    absolute_error = Column(Float, nullable=True)
    percentage_error = Column(Float, nullable=True)
    
    status = Column(String, nullable=False, default="GENERATED") # GENERATED, OPEN, CLOSED, INSUFFICIENT_DATA
