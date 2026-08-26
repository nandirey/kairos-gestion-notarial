from sqlalchemy import Column, Integer, String, DateTime, Float
from sqlalchemy.sql import func
from app.models.base import Base

class AnalyticsWorkflowMetric(Base):
    """
    Workflow Aggregate Projection para entender el comportamiento del Workflow Engine.
    """
    __tablename__ = "analytics_workflow_metrics"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    workflow_type = Column(String(100), nullable=False) # e.g. "compraventa", "sucesion"
    date_ref = Column(String(10), nullable=False) # Format YYYY-MM-DD
    
    started_count = Column(Integer, default=0, nullable=False)
    completed_count = Column(Integer, default=0, nullable=False)
    
    total_duration_seconds = Column(Float, default=0.0, nullable=False)
    total_active_time_seconds = Column(Float, default=0.0, nullable=False)
    total_waiting_time_seconds = Column(Float, default=0.0, nullable=False)
    total_queue_time_seconds = Column(Float, default=0.0, nullable=False)
    
    sla_met_count = Column(Integer, default=0, nullable=False)
    sla_breach_count = Column(Integer, default=0, nullable=False)
    
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
