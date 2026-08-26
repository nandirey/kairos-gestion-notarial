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
            session.add(AnalyticsDailyMetric(date_ref=dt.strftime("%Y-%m-%d"), revenue=float(i * 5)))
        await session.commit()
        
        def_a = ForecastDefinition(version=1, id="def-a", metric_name="revenue", dimension="global", horizon_days=7, strategy="moving_average")
        def_b = ForecastDefinition(version=1, id="def-b", metric_name="revenue", dimension="global", horizon_days=7, strategy="linear_trend")
        
        snap_a1 = await ForecastEngine.generate_forecast(session, def_a, cutoff)
        snap_a2 = await ForecastEngine.generate_forecast(session, def_a, cutoff)
        
        if snap_a1.predicted_value != snap_a2.predicted_value:
            return False
            
        snap_b = await ForecastEngine.generate_forecast(session, def_b, cutoff)
        if snap_a1.predicted_value == snap_b.predicted_value:
            return False
            
        return True
    finally:
        await session.rollback()
        await session.execute(text("DELETE FROM analytics_daily_metrics"))
        await session.execute(text("DELETE FROM analytics_forecast_snapshots"))
        await session.commit()
        await session.close()
