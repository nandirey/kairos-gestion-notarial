import asyncio
from datetime import datetime, UTC
from app.analytics.forecasting.models import ForecastDefinition
from app.analytics.forecasting.forecast_engine import ForecastEngine
from app.analytics.projections.daily_metrics import AnalyticsDailyMetric
from app.infrastructure.database.session import async_session_maker
from sqlalchemy import text

async def check() -> bool:
    session = async_session_maker()
    try:
        cutoff = datetime(2026, 8, 15, tzinfo=UTC)
        for i in range(10, 16):
            dt = datetime(2026, 8, i, tzinfo=UTC).date()
            session.add(AnalyticsDailyMetric(date_ref=dt.strftime("%Y-%m-%d"), revenue=float(i * 10)))
        await session.commit()
        
        definition = ForecastDefinition(version=1, id="def-1", metric_name="revenue", dimension="global", horizon_days=7, strategy="moving_average")
        snapshot_a = await ForecastEngine.generate_forecast(session, definition, cutoff)
        
        for i in range(16, 18):
            dt = datetime(2026, 8, i, tzinfo=UTC).date()
            session.add(AnalyticsDailyMetric(date_ref=dt.strftime("%Y-%m-%d"), revenue=900.0))
        await session.commit()
        
        snapshot_b = await ForecastEngine.generate_forecast(session, definition, cutoff)
        
        if snapshot_a.predicted_value != snapshot_b.predicted_value:
            print(f"  [!] LEAKAGE: A={snapshot_a.predicted_value}, B={snapshot_b.predicted_value}")
            return False
            
        return True
    finally:
        await session.rollback()
        await session.execute(text("DELETE FROM analytics_daily_metrics"))
        await session.execute(text("DELETE FROM analytics_forecast_snapshots"))
        await session.commit()
        await session.close()
