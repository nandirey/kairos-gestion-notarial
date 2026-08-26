from datetime import date, timedelta
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.analytics.projections.daily_metrics import AnalyticsDailyMetric
from app.analytics.projections.workflow_metrics import AnalyticsWorkflowMetric

class AnalyticsQuery:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_kpis_for_period(self, start_date: date, end_date: date) -> dict:
        """
        Calcula KPIs agregados para un período consultando la proyección diaria.
        """
        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")

        stmt = select(
            func.sum(AnalyticsDailyMetric.expedientes_created).label('total_creados'),
            func.sum(AnalyticsDailyMetric.expedientes_completed).label('total_completados'),
            func.sum(AnalyticsDailyMetric.tasks_completed).label('total_tareas'),
            func.sum(AnalyticsDailyMetric.workflows_started).label('total_workflows'),
            func.sum(AnalyticsDailyMetric.revenue).label('total_revenue')
        ).where(
            AnalyticsDailyMetric.date_ref >= start_str,
            AnalyticsDailyMetric.date_ref <= end_str
        )

        result = await self.session.execute(stmt)
        row = result.fetchone()

        if not row or row.total_creados is None:
            return {
                "expedientes_creados": 0,
                "expedientes_completados": 0,
                "tareas_completadas": 0,
                "workflows_iniciados": 0,
                "ingresos_generados": 0
            }

        return {
            "expedientes_creados": int(row.total_creados or 0),
            "expedientes_completados": int(row.total_completados or 0),
            "tareas_completadas": int(row.total_tareas or 0),
            "workflows_iniciados": int(row.total_workflows or 0),
            "ingresos_generados": int(row.total_revenue or 0)
        }

    async def get_daily_trend(self, start_date: date, end_date: date, metric: str = "expedientes_created"):
        """
        Obtiene la tendencia diaria de una métrica.
        """
        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")

        stmt = select(
            AnalyticsDailyMetric.date_ref,
            getattr(AnalyticsDailyMetric, metric)
        ).where(
            AnalyticsDailyMetric.date_ref >= start_str,
            AnalyticsDailyMetric.date_ref <= end_str
        ).order_by(AnalyticsDailyMetric.date_ref.asc())

        result = await self.session.execute(stmt)
        return [{"date": row.date_ref, "value": getattr(row, metric)} for row in result.all()]
    async def get_workflow_metrics_for_period(self, start_date: date, end_date: date) -> list[dict]:
        """
        Calcula métricas de workflows agregadas por tipo de workflow.
        """
        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")

        stmt = select(
            AnalyticsWorkflowMetric.workflow_type,
            func.sum(AnalyticsWorkflowMetric.started_count).label('total_started'),
            func.sum(AnalyticsWorkflowMetric.completed_count).label('total_completed'),
            func.sum(AnalyticsWorkflowMetric.total_duration_seconds).label('total_duration'),
            func.sum(AnalyticsWorkflowMetric.sla_met_count).label('total_sla_met'),
            func.sum(AnalyticsWorkflowMetric.sla_breach_count).label('total_sla_breach')
        ).where(
            AnalyticsWorkflowMetric.date_ref >= start_str,
            AnalyticsWorkflowMetric.date_ref <= end_str
        ).group_by(AnalyticsWorkflowMetric.workflow_type)

        result = await self.session.execute(stmt)
        
        metrics = []
        for row in result.all():
            completed = int(row.total_completed or 0)
            duration = float(row.total_duration or 0.0)
            avg_duration = duration / completed if completed > 0 else 0.0
            
            metrics.append({
                "workflow_type": row.workflow_type,
                "started": int(row.total_started or 0),
                "completed": completed,
                "avg_duration_seconds": avg_duration,
                "sla_met": int(row.total_sla_met or 0),
                "sla_breach": int(row.total_sla_breach or 0)
            })
            
        return metrics
