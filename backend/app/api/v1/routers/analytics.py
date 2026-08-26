from datetime import date, timedelta, datetime
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.session import get_async_session
from app.api.deps import get_current_active_user
from app.models.core import Usuario
from app.analytics.queries.analytics_query import AnalyticsQuery
from app.analytics.domain.metric_engine import AnalyticsQuery as EngineQuery, MetricEngine

router = APIRouter()


# ─────────────────────────────────────────────────────────────────────────────
# B2: Dashboard clásico
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/kpis", response_model=Dict[str, Any])
async def get_dashboard_kpis(
    days: int = Query(30, ge=1, le=365),
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """KPIs agregados del período para el Executive Dashboard."""
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)
    query = AnalyticsQuery(session)
    kpis = await query.get_kpis_for_period(start_date, end_date)
    return {"period": {"start": str(start_date), "end": str(end_date), "days": days}, "kpis": kpis}


@router.get("/trend", response_model=Dict[str, Any])
async def get_dashboard_trend(
    metric: str = Query("expedientes_created"),
    days: int = Query(30, ge=1, le=365),
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """Tendencia diaria de una métrica."""
    valid = ["expedientes_created", "expedientes_completed", "tasks_completed", "workflows_started", "revenue"]
    if metric not in valid:
        metric = "expedientes_created"
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)
    query = AnalyticsQuery(session)
    trend = await query.get_daily_trend(start_date, end_date, metric=metric)
    return {"metric": metric, "period": {"start": str(start_date), "end": str(end_date), "days": days}, "data": trend}


@router.get("/workflow-metrics", response_model=Dict[str, Any])
async def get_workflow_metrics(
    days: int = Query(30, ge=1, le=365),
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """Métricas de workflows agregadas por tipo de trámite."""
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)
    query = AnalyticsQuery(session)
    metrics = await query.get_workflow_metrics_for_period(start_date, end_date)
    return {"period": {"start": str(start_date), "end": str(end_date), "days": days}, "data": metrics}


@router.post("/query", response_model=Dict[str, Any])
async def execute_analytics_query(
    query_payload: EngineQuery,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """
    Analytics Explorer (Metric Engine).
    Acepta métricas del catálogo, dimensiones, filtros y rango de fechas.
    """
    engine = MetricEngine(session)
    try:
        results = await engine.execute(query_payload)
        return {"query": query_payload.model_dump(), "data": results, "status": "success"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ─────────────────────────────────────────────────────────────────────────────
# B3: Process Mining
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/process-mining", response_model=Dict[str, Any])
async def get_process_mining(
    workflow_type: Optional[str] = Query(None, description="Filtrar por tipo de trámite"),
    top: int = Query(10, ge=1, le=50, description="Top N caminos por frecuencia"),
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """
    Process Mining: Top caminos reales detectados a partir de los eventos de dominio.
    Muestra frecuencia, duración promedio, rework y conformance por path.
    """
    from app.analytics.projections.process_mining import AnalyticsProcessMining

    stmt = (
        select(AnalyticsProcessMining)
        .order_by(desc(AnalyticsProcessMining.path_frequency))
        .limit(top)
    )
    if workflow_type:
        stmt = stmt.where(AnalyticsProcessMining.workflow_type == workflow_type)

    result = await session.execute(stmt)
    paths = result.scalars().all()

    total_frequency = sum(p.path_frequency for p in paths)

    data = []
    for p in paths:
        avg_duration = p.duration_seconds / p.path_frequency if p.path_frequency > 0 else 0
        share = (p.path_frequency / total_frequency * 100) if total_frequency > 0 else 0
        data.append({
            "path_id": p.path_id,
            "workflow_type": p.workflow_type,
            "step_sequence": p.step_sequence,
            "frequency": p.path_frequency,
            "frequency_share_pct": round(share, 1),
            "avg_duration_seconds": round(avg_duration, 1),
            "rework_count": p.rework_count,
            "conformance_score": round(p.conformance_score, 3),
            "first_seen_at": p.first_seen_at.isoformat() if p.first_seen_at else None,
            "last_seen_at": p.last_seen_at.isoformat() if p.last_seen_at else None,
        })

    return {
        "workflow_type": workflow_type or "all",
        "total_paths_analyzed": len(data),
        "data": data
    }


# ─────────────────────────────────────────────────────────────────────────────
# B3: Financial Intelligence
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/financial", response_model=Dict[str, Any])
async def get_financial_intelligence(
    days: int = Query(30, ge=1, le=365),
    workflow_type: Optional[str] = Query(None),
    user_role: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """
    Financial Intelligence: Revenue, Cost-to-Serve, Contribution, Margin y Revenue/Hour
    agregados por workflow_type y/o user_role.
    profit_margin es NULL cuando revenue = 0 (ausencia de base económica, no 0% de margen).
    """
    from app.analytics.projections.financial_metrics import AnalyticsFinancialMetric

    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)
    start_str = start_date.strftime("%Y-%m-%d")
    end_str = end_date.strftime("%Y-%m-%d")

    stmt = select(
        AnalyticsFinancialMetric.workflow_type,
        AnalyticsFinancialMetric.currency,
        func.sum(AnalyticsFinancialMetric.revenue).label("total_revenue"),
        func.sum(AnalyticsFinancialMetric.active_time_seconds).label("total_active_time_seconds"),
        func.sum(AnalyticsFinancialMetric.labor_cost).label("total_labor_cost"),
        func.sum(AnalyticsFinancialMetric.cost_to_serve).label("total_cost_to_serve"),
    ).where(
        AnalyticsFinancialMetric.date_ref >= start_str,
        AnalyticsFinancialMetric.date_ref <= end_str,
    ).group_by(AnalyticsFinancialMetric.workflow_type, AnalyticsFinancialMetric.currency)

    if workflow_type:
        stmt = stmt.where(AnalyticsFinancialMetric.workflow_type == workflow_type)
    if user_role:
        stmt = stmt.where(AnalyticsFinancialMetric.user_role == user_role)

    result = await session.execute(stmt)
    rows = result.all()

    data = []
    for row in rows:
        revenue = float(row.total_revenue or 0)
        cost = float(row.total_cost_to_serve or 0)
        contribution = revenue - cost
        active_hours = float(row.total_active_time_seconds or 0) / 3600.0

        # QG-B09: profit_margin = NULL si no hay base económica
        profit_margin = (contribution / revenue) if revenue > 0 else None
        revenue_per_hour = (revenue / active_hours) if active_hours > 0 else None
        contribution_per_hour = (contribution / active_hours) if active_hours > 0 else None

        data.append({
            "workflow_type": row.workflow_type,
            "currency": row.currency,
            "revenue": round(revenue, 2),
            "active_time_hours": round(active_hours, 2),
            "labor_cost": round(float(row.total_labor_cost or 0), 2),
            "cost_to_serve": round(cost, 2),
            "contribution": round(contribution, 2),
            "profit_margin": round(profit_margin, 4) if profit_margin is not None else None,
            "revenue_per_hour": round(revenue_per_hour, 2) if revenue_per_hour is not None else None,
            "contribution_per_hour": round(contribution_per_hour, 2) if contribution_per_hour is not None else None,
        })

    return {
        "period": {"start": start_str, "end": end_str, "days": days},
        "data": data
    }


# ─────────────────────────────────────────────────────────────────────────────
# B3: Customer Intelligence
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/customers", response_model=Dict[str, Any])
async def get_customer_intelligence(
    top: int = Query(20, ge=1, le=100, description="Top N clientes por revenue"),
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """
    Customer Intelligence: Top clientes por revenue histórico, profitabilidad y concentración.
    customer_total_revenue = ingreso histórico real. No es LTV estimado.
    customer_revenue_concentration = porcentaje que representa el Top N sobre el total.
    """
    from app.analytics.projections.customer_metrics import AnalyticsCustomerMetric

    # Total global para concentración (QG-B08: misma currency)
    total_result = await session.execute(
        select(func.sum(AnalyticsCustomerMetric.customer_total_revenue))
    )
    global_revenue = float(total_result.scalar() or 0)

    # Top N clientes
    stmt = (
        select(AnalyticsCustomerMetric)
        .order_by(desc(AnalyticsCustomerMetric.customer_total_revenue))
        .limit(top)
    )
    result = await session.execute(stmt)
    customers = result.scalars().all()

    top_revenue = sum(c.customer_total_revenue for c in customers)
    concentration_pct = (top_revenue / global_revenue * 100) if global_revenue > 0 else 0

    data = []
    for c in customers:
        c_dict = {
            "customer_id": c.customer_id,
            "total_expedientes": c.total_expedientes,
            "frequency_per_year": round(c.frequency_per_year, 2),
            "customer_total_revenue": round(c.customer_total_revenue, 2),
            "currency": c.currency,
            "total_labor_cost": round(c.total_labor_cost, 2),
            "profitability": round(c.profitability, 2) if c.profitability is not None else None,
            "first_activity_date": c.first_activity_date.isoformat() if c.first_activity_date else None,
            "last_activity_date": c.last_activity_date.isoformat() if c.last_activity_date else None,
        }
        
        # Integrar Health Score (v1)
        # Aproximación: SLA_compliance no está directo en AnalyticsCustomerMetric para el MVP
        # Simplificaremos asumiendo neutral si no tenemos el dato real, pero calculando en base a margin
        profit_margin = c.profitability / c.customer_total_revenue if c.customer_total_revenue > 0 else 0
        from app.analytics.domain.customer_health import CustomerHealthEngine
        health = CustomerHealthEngine.get_health_summary(c.customer_id, 1.0, 0.0, profit_margin) # Dummy SLA for now
        
        c_dict["health_status"] = health["health_status"]
        c_dict["health_reasons"] = health["reasons"]
        
        data.append(c_dict)

    return {
        "top": top,
        "global_revenue": round(global_revenue, 2),
        "top_revenue": round(top_revenue, 2),
        "concentration_pct": round(concentration_pct, 1),
        "concentration_warning": concentration_pct > 50,
        "data": data
    }


# ─────────────────────────────────────────────────────────────────────────────
# B3: Metric Catalog (introspección)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/catalog", response_model=Dict[str, Any])
async def get_metric_catalog(
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """
    Expone el Metric Catalog completo: qué métricas existen, su tipo y fuente.
    Útil para el Analytics Explorer para autocompletar y validar consultas.
    """
    from app.analytics.domain.metric_engine import METRIC_CATALOG
    return {
        "total_metrics": len(METRIC_CATALOG),
        "metrics": {
            name: {
                "type": m.type,
                "aggregation": m.aggregation,
                "source_projection": m.source_projection,
                "field": m.field,
                "unit": m.unit,
                "version": m.version,
                "definition_hash": m.definition_hash
            }
            for name, m in METRIC_CATALOG.items()
        }
    }


# ─────────────────────────────────────────────────────────────────────────────
# B3.5: Unit Economics & Auditability
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/unit-economics", response_model=Dict[str, Any])
async def get_unit_economics(
    workflow_type: Optional[str] = Query(None),
    days: int = Query(30, ge=1, le=365),
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """
    Unit Economics: Analiza los costos y contribuciones promedios por unidad de trabajo (workflow).
    """
    from app.analytics.projections.financial_metrics import AnalyticsFinancialMetric

    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)
    start_str = start_date.strftime("%Y-%m-%d")
    end_str = end_date.strftime("%Y-%m-%d")

    # Contar unidades (eventos de ingresos = completion de expediente)
    stmt = select(
        AnalyticsFinancialMetric.workflow_type,
        func.count(AnalyticsFinancialMetric.id).label("total_units"),
        func.avg(AnalyticsFinancialMetric.revenue).label("avg_revenue"),
        func.avg(AnalyticsFinancialMetric.labor_cost).label("avg_labor_cost"),
        func.avg(AnalyticsFinancialMetric.cost_to_serve).label("avg_cost_to_serve")
    ).where(
        AnalyticsFinancialMetric.date_ref >= start_str,
        AnalyticsFinancialMetric.date_ref <= end_str,
        AnalyticsFinancialMetric.revenue > 0  # solo transacciones completas
    ).group_by(AnalyticsFinancialMetric.workflow_type)

    if workflow_type:
        stmt = stmt.where(AnalyticsFinancialMetric.workflow_type == workflow_type)

    result = await session.execute(stmt)
    rows = result.all()

    data = []
    for row in rows:
        rev = float(row.avg_revenue or 0)
        cost = float(row.avg_cost_to_serve or 0)
        contribution = rev - cost
        margin = (contribution / rev) if rev > 0 else None

        data.append({
            "workflow_type": row.workflow_type,
            "total_units_completed": row.total_units,
            "avg_revenue_per_unit": round(rev, 2),
            "avg_cost_per_unit": round(cost, 2),
            "avg_contribution_per_unit": round(contribution, 2),
            "avg_profit_margin": round(margin, 4) if margin is not None else None
        })

    return {
        "period": {"start": start_str, "end": end_str, "days": days},
        "data": data
    }


@router.get("/audit/{metric_name}", response_model=Dict[str, Any])
async def get_metric_audit(
    metric_name: str,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """
    Auditabilidad: Devuelve el historial de versiones y cambios de definición de una métrica.
    """
    from app.analytics.domain.metric_version import MetricVersion
    
    stmt = (
        select(MetricVersion)
        .where(MetricVersion.metric_name == metric_name)
        .order_by(desc(MetricVersion.version))
    )
    result = await session.execute(stmt)
    versions = result.scalars().all()
    
    if not versions:
        # Fallback a ver si está en el catálogo actual
        from app.analytics.domain.metric_engine import METRIC_CATALOG
        m_def = METRIC_CATALOG.get(metric_name)
        if not m_def:
            raise HTTPException(status_code=404, detail="Métrica no encontrada en catálogo ni en historial")
        
        return {
            "metric_name": metric_name,
            "current_definition_hash": m_def.definition_hash,
            "history": []
        }

    return {
        "metric_name": metric_name,
        "current_definition_hash": versions[0].definition_hash,
        "history": [
            {
                "version": v.version,
                "definition_hash": v.definition_hash,
                "formula": v.formula_description,
                "status": v.status,
                "effective_from": v.effective_from.isoformat() if v.effective_from else None,
                "effective_to": v.effective_to.isoformat() if v.effective_to else None,
            }
            for v in versions
        ]
    }
