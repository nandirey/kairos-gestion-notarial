from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.models.base import Base

class AnalyticsDailyMetric(Base):
    """
    Daily Aggregate Projection for fast Dashboard querying.
    """
    __tablename__ = "analytics_daily_metrics"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    date_ref = Column(String(10), nullable=False, unique=True) # Format YYYY-MM-DD
    
    expedientes_created = Column(Integer, default=0, nullable=False)
    expedientes_completed = Column(Integer, default=0, nullable=False)
    
    tasks_completed = Column(Integer, default=0, nullable=False)
    
    workflows_started = Column(Integer, default=0, nullable=False)
    workflows_completed = Column(Integer, default=0, nullable=False)
    
    sla_breaches = Column(Integer, default=0, nullable=False)
    
    revenue = Column(Integer, default=0, nullable=False) # En centavos o int
    
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
