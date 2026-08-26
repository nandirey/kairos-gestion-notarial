from sqlalchemy import select, cast, String
from app.infrastructure.database.session import async_session_maker
from app.analytics.projections.financial_metrics import AnalyticsFinancialMetric

async def check() -> bool:
    """
    QG: Temporal Integrity (ADR-B06)
    All financial metrics must have a valid rate_snapshot_hash.
    """
    async with async_session_maker() as session:
        stmt = select(AnalyticsFinancialMetric).where(AnalyticsFinancialMetric.rate_snapshot_hash.is_(None))
        res = await session.execute(stmt)
        if res.first():
            return False
            
        # Optional: check if rate_effective_from <= date_ref
        stmt = select(AnalyticsFinancialMetric).where(cast(AnalyticsFinancialMetric.rate_effective_from, String) > AnalyticsFinancialMetric.date_ref)
        res = await session.execute(stmt)
        if res.first():
            return False
            
        return True
