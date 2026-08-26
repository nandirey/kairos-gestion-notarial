from typing import List, Optional, Any, Literal
from pydantic import BaseModel, Field
import hashlib
import json
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.analytics.projections.daily_metrics import AnalyticsDailyMetric
from app.analytics.projections.workflow_metrics import AnalyticsWorkflowMetric
from app.analytics.projections.sla_metrics import AnalyticsSlaMetric
from app.analytics.projections.workload_metrics import AnalyticsWorkloadMetric
from app.analytics.projections.financial_metrics import AnalyticsFinancialMetric
from app.analytics.projections.customer_metrics import AnalyticsCustomerMetric
from app.analytics.projections.process_mining import AnalyticsProcessMining

PROJECTIONS = {
    "analytics_workflow_metrics": AnalyticsWorkflowMetric,
    "analytics_sla_metrics": AnalyticsSlaMetric,
    "analytics_workload_metrics": AnalyticsWorkloadMetric,
    "analytics_daily_metrics": AnalyticsDailyMetric,
    "analytics_financial_metrics": AnalyticsFinancialMetric,
    "analytics_customer_metrics": AnalyticsCustomerMetric,
    "analytics_process_mining": AnalyticsProcessMining,
}


# --- DSL Restringido (ADR: No arbitrario) ---
AggType = Literal["COUNT", "SUM", "AVG", "MIN", "MAX", "RATE"]
FilterOperator = Literal["eq", "neq", "gt", "lt", "gte", "lte", "in", "between"]

class FilterDef(BaseModel):
    field: str
    operator: FilterOperator
    value: Any

class DateRange(BaseModel):
    from_date: str
    to_date: str

class AnalyticsQuery(BaseModel):
    metrics: List[str]
    dimensions: Optional[List[str]] = None
    filters: Optional[List[FilterDef]] = None
    date_range: Optional[DateRange] = None
    order_by: Optional[str] = None
    limit: Optional[int] = None

class MetricDef(BaseModel):
    name: str
    type: str  # e.g., "time", "percentage", "count"
    aggregation: AggType
    source_projection: str  # Tabla destino (e.g., "analytics_workflow_metrics")
    field: str  # Campo a agregar
    unit: str = ""
    dimensions: List[str] = Field(default_factory=list)
    version: int = 1
    formula_description: str = ""
    definition_hash: str = ""

    def __init__(self, **data):
        super().__init__(**data)
        dims_json = json.dumps(sorted(self.dimensions))
        raw = f"{self.formula_description}:{self.source_projection}:{self.aggregation}:{dims_json}"
        # Bypass validation to set definition_hash
        object.__setattr__(self, "definition_hash", hashlib.sha256(raw.encode()).hexdigest())

# --- Catálogo de Métricas (B2 + B3) ---
# Principio: El Catalog debe crecer, no el Engine.
# Ninguna métrica nueva requiere hardcodear lógica nueva en MetricEngine.
METRIC_CATALOG = {
    # ── B2: Workflow Intelligence ──────────────────────────────────────────────
    "workflow_completion_time": MetricDef(
        name="workflow_completion_time",
        type="time",
        aggregation="AVG",
        source_projection="analytics_workflow_metrics",
        field="total_duration_seconds"
    ),
    "active_time": MetricDef(
        name="active_time",
        type="time",
        aggregation="AVG",
        source_projection="analytics_workflow_metrics",
        field="total_active_time_seconds"
    ),
    "sla_compliance": MetricDef(
        name="sla_compliance",
        type="percentage",
        aggregation="SUM",
        source_projection="analytics_sla_metrics",
        field="on_time"
    ),
    "tasks_created": MetricDef(
        name="tasks_created",
        type="count",
        aggregation="SUM",
        source_projection="analytics_workload_metrics",
        field="tasks_created"
    ),
    # ── B3: Financial Intelligence ─────────────────────────────────────────────
    "revenue": MetricDef(
        name="revenue",
        type="currency",
        aggregation="SUM",
        source_projection="analytics_financial_metrics",
        field="revenue"
    ),
    "labor_cost": MetricDef(
        name="labor_cost",
        type="currency",
        aggregation="SUM",
        source_projection="analytics_financial_metrics",
        field="labor_cost"
    ),
    "cost_to_serve": MetricDef(
        name="cost_to_serve",
        type="currency",
        aggregation="SUM",
        source_projection="analytics_financial_metrics",
        field="cost_to_serve"
    ),
    "contribution": MetricDef(
        name="contribution",
        type="currency",
        aggregation="SUM",
        source_projection="analytics_financial_metrics",
        field="contribution"
    ),
    "profit_margin": MetricDef(
        name="profit_margin",
        type="percentage",
        aggregation="AVG",
        source_projection="analytics_financial_metrics",
        field="profit_margin"   # NULL si revenue=0 (QG-B09)
    ),
    "revenue_per_hour": MetricDef(
        name="revenue_per_hour",
        type="currency",
        aggregation="AVG",
        source_projection="analytics_financial_metrics",
        field="revenue_per_hour"
    ),
    "contribution_per_hour": MetricDef(
        name="contribution_per_hour",
        type="currency",
        aggregation="AVG",
        source_projection="analytics_financial_metrics",
        field="contribution_per_hour"
    ),
    # ── B3: Customer Intelligence ──────────────────────────────────────────────
    "customer_total_revenue": MetricDef(
        name="customer_total_revenue",
        type="currency",
        aggregation="SUM",
        source_projection="analytics_customer_metrics",
        field="customer_total_revenue"
    ),
    "customer_profitability": MetricDef(
        name="customer_profitability",
        type="currency",
        aggregation="SUM",
        source_projection="analytics_customer_metrics",
        field="profitability"
    ),
    # ── B3: Process Mining ─────────────────────────────────────────────────────
    "process_path_frequency": MetricDef(
        name="process_path_frequency",
        type="count",
        aggregation="SUM",
        source_projection="analytics_process_mining",
        field="path_frequency"
    ),
    "process_conformance": MetricDef(
        name="process_conformance",
        type="percentage",
        aggregation="AVG",
        source_projection="analytics_process_mining",
        field="conformance_score"
    ),
}

class QueryPlanner:
    """
    Decide qué tabla usar basándose en las métricas solicitadas.
    Para el MVP, si todas las métricas apuntan a la misma tabla, devuelve esa tabla.
    Si cruzan tablas, esto podría lanzar un error o generar un JOIN (fuera de scope MVP).
    """
    def plan(self, query: AnalyticsQuery) -> str:
        sources = set()
        for m_name in query.metrics:
            m_def = METRIC_CATALOG.get(m_name)
            if not m_def:
                raise ValueError(f"Metric '{m_name}' not found in Catalog")
            sources.add(m_def.source_projection)
            
        if len(sources) > 1:
            raise NotImplementedError("Cross-projection queries not yet supported by QueryPlanner.")
            
        return sources.pop()

class MetricEngine:
    """
    Toma un AnalyticsQuery, usa el QueryPlanner, lo compila a SQLAlchemy y lo ejecuta.
    Mantiene la seguridad garantizando que no se inyecte SQL arbitrario.
    """
    def __init__(self, session: AsyncSession):
        self.session = session
        self.planner = QueryPlanner()

    async def execute(self, query: AnalyticsQuery) -> List[dict]:
        source = self.planner.plan(query)
        model = PROJECTIONS.get(source)
        
        if not model:
            raise ValueError(f"Proyección desconocida: {source}")
            
        select_exprs = []
        
        # Dimensiones
        if query.dimensions:
            for dim in query.dimensions:
                select_exprs.append(getattr(model, dim).label(dim))
                
        # Métricas
        for m_name in query.metrics:
            m_def = METRIC_CATALOG[m_name]
            field_attr = getattr(model, m_def.field)
            if m_def.aggregation == "SUM":
                select_exprs.append(func.sum(field_attr).label(m_name))
            elif m_def.aggregation == "AVG":
                select_exprs.append(func.avg(field_attr).label(m_name))
            elif m_def.aggregation == "COUNT":
                select_exprs.append(func.count(field_attr).label(m_name))
            elif m_def.aggregation == "MAX":
                select_exprs.append(func.max(field_attr).label(m_name))
            elif m_def.aggregation == "MIN":
                select_exprs.append(func.min(field_attr).label(m_name))
                
        stmt = select(*select_exprs)
        
        # Fechas
        if query.date_range:
            stmt = stmt.where(model.date_ref >= query.date_range.from_date)
            stmt = stmt.where(model.date_ref <= query.date_range.to_date)
            
        # Filtros MVP
        if query.filters:
            for f in query.filters:
                attr = getattr(model, f.field)
                if f.operator == "eq":
                    stmt = stmt.where(attr == f.value)
                elif f.operator == "in":
                    stmt = stmt.where(attr.in_(f.value))
                    
        # Group By
        if query.dimensions:
            for dim in query.dimensions:
                stmt = stmt.group_by(getattr(model, dim))
                
        result = await self.session.execute(stmt)
        
        data = []
        for row in result.all():
            row_dict = {}
            if query.dimensions:
                for dim in query.dimensions:
                    row_dict[dim] = getattr(row, dim)
            for m_name in query.metrics:
                # cast decimal/float as needed or just float
                val = getattr(row, m_name)
                row_dict[m_name] = float(val) if val is not None else 0.0
            data.append(row_dict)
            
        return data
