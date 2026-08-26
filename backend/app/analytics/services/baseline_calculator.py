import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime, UTC
from sqlalchemy import select
from app.infrastructure.database.session import async_session_maker
from app.analytics.projections.baselines import AnalyticsBaseline

class BaselineCalculator:
    """
    Calculates statistical baselines for given metrics and dimensions.
    """
    
    @staticmethod
    async def calculate_and_store(
        metric_name: str, 
        dimension_key: str, 
        values: List[float],
        valid_until: Optional[datetime] = None
    ) -> AnalyticsBaseline:
        """
        Calculates baseline statistics from a list of values and stores it.
        """
        if not values:
            raise ValueError(f"Cannot calculate baseline for {metric_name} with empty values")
            
        avg = float(np.mean(values))
        std_dev = float(np.std(values)) if len(values) > 1 else 0.0
        p50 = float(np.percentile(values, 50))
        p90 = float(np.percentile(values, 90))
        
        # Keep only the last 14 points for trend detection
        last_points = values[-14:]
        
        baseline = AnalyticsBaseline(
            metric_name=metric_name,
            dimension_key=dimension_key,
            average=avg,
            std_dev=std_dev,
            p50=p50,
            p90=p90,
            sample_size=len(values),
            calculated_at=datetime.now(UTC),
            valid_until=valid_until,
            last_data_points=last_points
        )
        
        async with async_session_maker() as session:
            session.add(baseline)
            await session.commit()
            
        return baseline
