from sqlalchemy.orm import Session
from sqlalchemy import select, and_
from datetime import datetime, UTC
from typing import Dict, Any

from app.analytics.forecasting.models import ForecastSnapshot
from app.analytics.projections.daily_metrics import AnalyticsDailyMetric

class AccuracyEngine:
    """
    Evaluates forecast snapshots whose target_date has passed.
    """
    
    @classmethod
    async def evaluate_pending_snapshots(cls, session: Session) -> int:
        """
        Finds all OPEN or GENERATED snapshots where target_date <= today,
        looks up the actual value, calculates error, and marks them CLOSED.
        Returns the number of closed snapshots.
        """
        now = datetime.now(UTC)
        
        stmt = select(ForecastSnapshot).where(
            and_(
                ForecastSnapshot.status.in_(["GENERATED", "OPEN"]),
                ForecastSnapshot.target_date <= now
            )
        )
        
        result = await session.execute(stmt)
        snapshots = result.scalars().all()
        
        closed_count = 0
        
        for snapshot in snapshots:
            # Look up actual value for the target_date
            
            column = getattr(AnalyticsDailyMetric, snapshot.metric_name, None)
            if column is None:
                continue
                
            actual_stmt = select(column).where(
                AnalyticsDailyMetric.date_ref == snapshot.target_date.strftime("%Y-%m-%d")
            )

            actual_res = await session.execute(actual_stmt)
            actual_val = actual_res.scalar_one_or_none()
            
            if actual_val is None:
                # Actual data not available yet for some reason
                continue
                
            # Calculate errors
            snapshot.actual_value = actual_val
            snapshot.absolute_error = abs(snapshot.predicted_value - actual_val)
            
            if actual_val != 0:
                snapshot.percentage_error = (snapshot.absolute_error / abs(actual_val)) * 100
            else:
                snapshot.percentage_error = 0.0 if snapshot.predicted_value == 0 else float('inf')
                
            snapshot.status = "CLOSED"
            closed_count += 1
            
        await session.commit()
        return closed_count

    @classmethod
    async def calculate_strategy_performance(cls, session: Session, metric_name: str) -> Dict[str, Any]:
        """
        Calculates MAE and MAPE grouped by strategy for a specific metric.
        """
        stmt = select(ForecastSnapshot).where(
            and_(
                ForecastSnapshot.metric_name == metric_name,
                ForecastSnapshot.status == "CLOSED"
            )
        )
        
        result = await session.execute(stmt)
        snapshots = result.scalars().all()
        
        performance = {}
        
        for snap in snapshots:
            strat = snap.strategy
            if strat not in performance:
                performance[strat] = {"absolute_errors": [], "percentage_errors": []}
                
            if snap.absolute_error is not None:
                performance[strat]["absolute_errors"].append(snap.absolute_error)
            if snap.percentage_error is not None and snap.percentage_error != float('inf'):
                performance[strat]["percentage_errors"].append(snap.percentage_error)
                
        # Aggregate
        stats = {}
        for strat, data in performance.items():
            abs_errs = data["absolute_errors"]
            pct_errs = data["percentage_errors"]
            
            stats[strat] = {
                "mae": sum(abs_errs) / len(abs_errs) if abs_errs else None,
                "mape": sum(pct_errs) / len(pct_errs) if pct_errs else None,
                "sample_size": len(abs_errs)
            }
            
        return stats
