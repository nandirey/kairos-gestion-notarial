from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.models.base import Base

class AnalyticsWorkloadMetric(Base):
    """
    Workload Aggregate Projection to track capacity and pending work.
    """
    __tablename__ = "analytics_workload_metrics"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    date_ref = Column(String(10), nullable=False) # Format YYYY-MM-DD
    
    active_users = Column(Integer, default=0, nullable=False)
    tasks_pending_start = Column(Integer, default=0, nullable=False)
    tasks_created = Column(Integer, default=0, nullable=False)
    tasks_completed = Column(Integer, default=0, nullable=False)
    tasks_pending_end = Column(Integer, default=0, nullable=False)
    
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
