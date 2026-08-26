from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.models.base import Base

class AnalyticsSlaMetric(Base):
    """
    SLA Aggregate Projection to track compliance, risks and breaches.
    """
    __tablename__ = "analytics_sla_metrics"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    date_ref = Column(String(10), nullable=False) # Format YYYY-MM-DD
    workflow_type = Column(String(100), nullable=False) # e.g. "compraventa"
    
    total_evaluated = Column(Integer, default=0, nullable=False)
    on_time = Column(Integer, default=0, nullable=False)
    at_risk = Column(Integer, default=0, nullable=False)
    breached = Column(Integer, default=0, nullable=False)
    
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
