from typing import List, Optional
from datetime import datetime, UTC
from sqlalchemy.orm import Session
from sqlalchemy import select, and_

from app.analytics.forecasting.models import ForecastDefinition, ForecastSnapshot
from app.analytics.forecasting.strategies.moving_average import MovingAverageStrategy
from app.analytics.forecasting.strategies.linear_trend import LinearTrendStrategy
from app.analytics.forecasting.strategies.seasonal_baseline import SeasonalBaselineStrategy
from app.analytics.forecasting.calendar import ForecastCalendar

# We need the base models to query historical data
# Since this is a generic engine, we'll query the MetricVersion catalogue to get raw data
# For MVP, assuming daily metrics table stores the daily aggregated values
from app.analytics.projections.daily_metrics import AnalyticsDailyMetric

class ForecastEngine:
    """
    Central engine for generating deterministic forecasts without knowing the business context.
    """
    
    STRATEGIES = {
        "moving_average": MovingAverageStrategy,
        "linear_trend": LinearTrendStrategy,
        "seasonal_baseline": SeasonalBaselineStrategy
    }
    
    @classmethod
    async def generate_forecast(
        cls, 
        session: Session, 
        definition: ForecastDefinition, 
        data_cutoff_at: datetime
    ) -> ForecastSnapshot:
        """
        Generates a ForecastSnapshot from a definition, using data strictly before data_cutoff_at.
        """
        # 1. Fetch historical data (strictly using cutoff)
        historical_values = await cls._fetch_historical_data(
            session, 
            definition.metric_name, 
            definition.dimension, 
            definition.baseline_period_days, 
            data_cutoff_at
        )
        
        # 2. Select Strategy
        strategy_class = cls.STRATEGIES.get(definition.strategy)
        if not strategy_class:
            raise ValueError(f"Unknown strategy: {definition.strategy}")
            
        # 3. Generate Forecast
        result = strategy_class.forecast(historical_values, definition.horizon_days)
        
        # 4. Calculate target date
        target_date = ForecastCalendar.get_target_date(data_cutoff_at, definition.horizon_days)
        
        # 5. Determine Currency (Mocked logic for simplicity, could be derived from metric catalog)
        # Currency isolation check: if metric contains "revenue", we assume UYU for MVP
        currency = "UYU" if "revenue" in definition.metric_name.lower() else None
        
        # 6. Create Snapshot
        snapshot = ForecastSnapshot(
            definition_id=definition.id,
            metric_name=definition.metric_name,
            dimension=definition.dimension,
            generated_at=datetime.now(UTC),
            data_cutoff_at=data_cutoff_at,
            target_date=target_date,
            horizon_days=definition.horizon_days,
            predicted_value=result["predicted_value"],
            currency=currency,
            strategy=definition.strategy,
            strategy_version=strategy_class.VERSION,
            forecast_version=definition.version,
            definition_hash=f"{definition.metric_name}:{definition.dimension}:{definition.horizon_days}",
            confidence=result["confidence"],
            status="GENERATED"
        )
        
        session.add(snapshot)
        await session.commit()
        await session.refresh(snapshot)
        
        return snapshot
        
    @classmethod
    async def _fetch_historical_data(
        cls, 
        session: Session, 
        metric_name: str, 
        dimension: str, 
        days: int, 
        cutoff: datetime
    ) -> List[float]:
        """
        Extracts historical values, strictly enforcing the cutoff date.
        """
        # Fetching from AnalyticsDailyMetric
        
        # Dynamically get the column based on metric_name
        column = getattr(AnalyticsDailyMetric, metric_name, None)
        if column is None:
            raise ValueError(f"Invalid metric name: {metric_name}")
            
        stmt = (
            select(column)
            .where(AnalyticsDailyMetric.date_ref <= cutoff.strftime("%Y-%m-%d"))
            .order_by(AnalyticsDailyMetric.date_ref.asc())
            .limit(days)
        )

        
        result = await session.execute(stmt)
        return [row[0] for row in result.all()]
