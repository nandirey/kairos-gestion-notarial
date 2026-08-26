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
        cutoff = datetime(2026, 8, 12, tzinfo=UTC)
        metric = AnalyticsDailyMetric(date_ref=cutoff.strftime("%Y-%m-%d"), revenue=1000.0, expedientes_created=40)
        session.add(metric)
        await session.commit()
        
        def_rev = ForecastDefinition(version=1, id="def-rev", metric_name="revenue", dimension="global", horizon_days=3, strategy="moving_average")
        def_work = ForecastDefinition(version=1, id="def-work", metric_name="expedientes_created", dimension="global", horizon_days=3, strategy="moving_average")
        
        snap_rev = await ForecastEngine.generate_forecast(session, def_rev, cutoff)
        snap_work = await ForecastEngine.generate_forecast(session, def_work, cutoff)
        
        if snap_rev.currency != "UYU":
            print(f"  [!] Rev currency: {snap_rev.currency}")
            return False
            
        if snap_work.currency is not None:
            print(f"  [!] Work currency: {snap_work.currency}")
            return False
            
        return True
    finally:
        await session.rollback()
        await session.execute(text("DELETE FROM analytics_daily_metrics"))
        await session.execute(text("DELETE FROM analytics_forecast_snapshots"))
        await session.commit()
        await session.close()
