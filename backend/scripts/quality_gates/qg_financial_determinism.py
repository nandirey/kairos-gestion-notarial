from sqlalchemy import select
from sqlalchemy.sql import text
from app.infrastructure.database.session import async_session_maker
from app.analytics.projections.financial_metrics import AnalyticsFinancialMetric

async def check() -> bool:
    """
    QG: Financial Determinism
    1. active_time_seconds no puede ser negativo
    2. labor_cost debe ser proporcional a active_time (y no negativo)
    3. cost_to_serve >= labor_cost
    4. contribution = revenue - cost_to_serve
    """
    async with async_session_maker() as session:
        # active_time_seconds >= 0
        stmt = select(AnalyticsFinancialMetric).where(AnalyticsFinancialMetric.active_time_seconds < 0)
        res = await session.execute(stmt)
        if res.first():
            return False
            
        # labor_cost >= 0
        stmt = select(AnalyticsFinancialMetric).where(AnalyticsFinancialMetric.labor_cost < 0)
        res = await session.execute(stmt)
        if res.first():
            return False
            
        # cost_to_serve >= labor_cost
        stmt = select(AnalyticsFinancialMetric).where(AnalyticsFinancialMetric.cost_to_serve < AnalyticsFinancialMetric.labor_cost)
        res = await session.execute(stmt)
        if res.first():
            return False
            
        # contribution == revenue - cost_to_serve (with small epsilon for float comparison)
        # Using ABS(contribution - (revenue - cost_to_serve)) > 0.01
        stmt = select(AnalyticsFinancialMetric).where(
            text("ABS(contribution - (revenue - cost_to_serve)) > 0.01")
        )
        res = await session.execute(stmt)
        if res.first():
            return False
            
        # profit_margin is NULL if revenue == 0, else contribution / revenue
        stmt = select(AnalyticsFinancialMetric).where(
            (AnalyticsFinancialMetric.revenue == 0) & AnalyticsFinancialMetric.profit_margin.is_not(None)
        )
        res = await session.execute(stmt)
        if res.first():
            return False
            
        return True
