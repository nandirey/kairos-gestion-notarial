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
        metric = AnalyticsDailyMetric(date_ref=cutoff.strftime("%Y-%m-%d"), revenue=100.0)
        session.add(metric)
        await session.commit()
        
        def_biz = ForecastDefinition(version=1, id="def-biz", metric_name="revenue", dimension="global", horizon_days=3, strategy="moving_average")
        snap = await ForecastEngine.generate_forecast(session, def_biz, cutoff)
        
        expected_target = datetime(2026, 8, 17, tzinfo=UTC)
        if snap.target_date.date() != expected_target.date():
            print(f"  [!] Expected {expected_target.date()}, got {snap.target_date.date()}")
            return False
            
        return True
    finally:
        await session.rollback()
        await session.execute(text("DELETE FROM analytics_daily_metrics"))
        await session.execute(text("DELETE FROM analytics_forecast_snapshots"))
        await session.commit()
        await session.close()
