import os

files = {
    'scripts/quality_gates/qg_b19_forecast_determinism.py': '''import asyncio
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
            metric = AnalyticsDailyMetric(date_ref=dt.strftime("%Y-%m-%d"), revenue=float(i * 10))
            session.add(metric)
        await session.commit()
        
        definition = ForecastDefinition(metric_name="revenue", dimension="global", horizon_days=7, strategy="moving_average")
        
        snapshot_a = await ForecastEngine.generate_forecast(session, definition, cutoff)
        snapshot_b = await ForecastEngine.generate_forecast(session, definition, cutoff)
        
        if snapshot_a.predicted_value != snapshot_b.predicted_value:
            print("  [!] Predicted values differ")
            return False
            
        return True
    finally:
        await session.rollback()
        await session.execute(text("DELETE FROM analytics_daily_metrics"))
        await session.execute(text("DELETE FROM analytics_forecast_snapshots"))
        await session.commit()
        await session.close()
''',

    'scripts/quality_gates/qg_b20_horizon_consistency.py': '''import asyncio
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
        
        def_biz = ForecastDefinition(metric_name="revenue", dimension="global", horizon_days=3, strategy="moving_average")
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
''',

    'scripts/quality_gates/qg_b21_future_leakage.py': '''import asyncio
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
        
        definition = ForecastDefinition(metric_name="revenue", dimension="global", horizon_days=7, strategy="moving_average")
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
''',

    'scripts/quality_gates/qg_b22_currency_isolation.py': '''import asyncio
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
        
        def_rev = ForecastDefinition(metric_name="revenue", dimension="global", horizon_days=3, strategy="moving_average")
        def_work = ForecastDefinition(metric_name="expedientes_created", dimension="global", horizon_days=3, strategy="moving_average")
        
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
''',

    'scripts/quality_gates/qg_b23_accuracy_calc.py': '''import asyncio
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
''',

    'scripts/quality_gates/qg_b24_replay_determinism.py': '''import asyncio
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
        
        def_a = ForecastDefinition(metric_name="revenue", dimension="global", horizon_days=7, strategy="moving_average")
        def_b = ForecastDefinition(metric_name="revenue", dimension="global", horizon_days=7, strategy="linear_trend")
        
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
'''
}

for path, code in files.items():
    with open(f"app/../{path}", "w", encoding="utf-8") as f:
        f.write(code)

print("All tests written.")
