import asyncio
from datetime import datetime, UTC, timedelta
from app.analytics.forecasting.models import ForecastSnapshot
from app.analytics.forecasting.accuracy import AccuracyEngine
from app.analytics.projections.daily_metrics import AnalyticsDailyMetric
from app.infrastructure.database.session import async_session_maker
from sqlalchemy import text

async def check() -> bool:
    session = async_session_maker()
    try:
        now = datetime.now(UTC)
        past_target = now - timedelta(days=2)
        future_target = now + timedelta(days=2)
        
        snap_past = ForecastSnapshot(definition_id="def-1", metric_name="revenue", dimension="global", generated_at=now - timedelta(days=9), data_cutoff_at=now - timedelta(days=9), target_date=past_target, horizon_days=7, predicted_value=100.0, strategy="moving_average", strategy_version="1.0", forecast_version=1, definition_hash="hash", confidence="MEDIUM", status="OPEN")
        snap_future = ForecastSnapshot(definition_id="def-2", metric_name="revenue", dimension="global", generated_at=now - timedelta(days=2), data_cutoff_at=now - timedelta(days=2), target_date=future_target, horizon_days=7, predicted_value=200.0, strategy="moving_average", strategy_version="1.0", forecast_version=1, definition_hash="hash", confidence="MEDIUM", status="OPEN")
        
        session.add(snap_past)
        session.add(snap_future)
        session.add(AnalyticsDailyMetric(date_ref=past_target.strftime("%Y-%m-%d"), revenue=120))
        await session.commit()
        
        closed_count = await AccuracyEngine.evaluate_pending_snapshots(session)
        
        if closed_count != 1:
            print(f"  [!] Expected 1 closed, got {closed_count}")
            return False
            
        await session.refresh(snap_past)
        if snap_past.status != "CLOSED" or snap_past.absolute_error != 20.0:
            return False
            
        return True
    finally:
        await session.rollback()
        await session.execute(text("DELETE FROM analytics_daily_metrics"))
        await session.execute(text("DELETE FROM analytics_forecast_snapshots"))
        await session.commit()
        await session.close()
