import asyncio
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import app.models
from sqlalchemy import select
from app.infrastructure.database.session import async_session_maker
from app.analytics.projections.workflow_metrics import AnalyticsWorkflowMetric

async def run():
    async with async_session_maker() as s:
        res = await s.execute(select(AnalyticsWorkflowMetric))
        metrics = res.scalars().all()
        for m in metrics:
            avg = m.total_duration_seconds / m.completed_count if m.completed_count > 0 else 0
            print(f"{m.date_ref} {m.workflow_type}: started {m.started_count}, completed {m.completed_count}, duration {avg}")
        
if __name__ == "__main__":
    asyncio.run(run())
