import hashlib
import json
from typing import Dict, Any, List, Tuple
from ..domain.models import Intent, QueryPlan

class QuestionParser:
    def parse(self, question: str) -> Tuple[Intent, Dict[str, Any], List[Intent]]:
        q = question.lower()
        if "cómo estamos" in q or "como estamos" in q:
            return Intent.AMBIGUOUS_INTENT, {}, [Intent.PERFORMANCE, Intent.FINANCIAL, Intent.OPERATIONS, Intent.RISK]
        if "rentabilidad" in q or "facturamos" in q or "costo" in q:
            return Intent.FINANCIAL, {"period": "LAST_30_DAYS"}, []
        if "productividad" in q or "tareas" in q:
            return Intent.PERFORMANCE, {"period": "LAST_30_DAYS"}, []
        if "cuello de botella" in q or "demorando" in q:
            return Intent.OPERATIONS, {"period": "LAST_30_DAYS"}, []
        if "riesgo" in q or "atrasado" in q:
            return Intent.RISK, {"period": "LAST_30_DAYS"}, []
        if "carga" in q or "pronóstico" in q:
            return Intent.FORECAST, {"period": "NEXT_7_DAYS"}, []
        
        return Intent.AMBIGUOUS_INTENT, {}, [Intent.PERFORMANCE, Intent.OPERATIONS, Intent.FINANCIAL, Intent.RISK, Intent.FORECAST]

class QueryPlanner:
    def build_plan(self, intent: Intent, entities: Dict[str, Any]) -> QueryPlan:
        plan = QueryPlan(
            intent=intent,
            metrics=self._get_metrics_for_intent(intent),
            dimensions=["workflow_type"],
            period=entities.get("period", "LAST_30_DAYS")
        )
        plan.query_plan_hash = self._calculate_hash(plan)
        return plan
        
    def _get_metrics_for_intent(self, intent: Intent) -> List[str]:
        mapping = {
            Intent.FINANCIAL: ["revenue", "cost", "margin"],
            Intent.PERFORMANCE: ["productivity", "user_performance"],
            Intent.OPERATIONS: ["bottlenecks", "waiting_time"],
            Intent.RISK: ["sla_breach_rate", "anomalies"],
            Intent.FORECAST: ["workload_forecast"]
        }
        return mapping.get(intent, [])

    def _calculate_hash(self, plan: QueryPlan) -> str:
        # Canonical representation for hashing
        d = {
            "intent": plan.intent.value,
            "metrics": sorted(plan.metrics),
            "dimensions": sorted(plan.dimensions),
            "period": plan.period
        }
        canonical = json.dumps(d, sort_keys=True)
        return hashlib.sha256(canonical.encode('utf-8')).hexdigest()

class QueryPlanValidator:
    def __init__(self):
        self.allowed_metrics = ["revenue", "cost", "margin", "productivity", "user_performance", "bottlenecks", "waiting_time", "sla_breach_rate", "anomalies", "workload_forecast"]
        
    def validate(self, plan: QueryPlan) -> bool:
        for metric in plan.metrics:
            if metric not in self.allowed_metrics:
                return False
        return True
