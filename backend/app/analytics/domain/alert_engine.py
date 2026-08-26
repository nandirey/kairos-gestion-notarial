from enum import Enum
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

class AlertSeverity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"

class AlertStatus(str, Enum):
    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"
    DISMISSED = "DISMISSED"

class AnalyticsAlert(BaseModel):
    alert_key: str # Identificador único para idempotencia (ej: "SLA_BREACH_EXP_1234")
    severity: AlertSeverity
    status: AlertStatus
    message: str
    created_at: datetime
    updated_at: datetime
    metadata: Optional[dict] = None

class AlertCondition(BaseModel):
    metric_name: str
    operator: str # "gt", "lt", etc
    threshold: float
    
class AlertRule(BaseModel):
    rule_id: str
    severity: AlertSeverity
    condition: AlertCondition
    evaluation_type: str # "event-driven" o "scheduled"

class AlertEngine:
    """
    Motor Híbrido de Alertas (ADR).
    Recibe señales (eventos o ejecuciones por scheduler) y evalúa si
    se cumplen las reglas de alerta.
    Las alertas detectadas no ejecutan acciones directamente, sino que
    las abren (estado OPEN) para que el Decision Engine las tome.
    """
    def __init__(self):
        self.rules: List[AlertRule] = []

    def load_rules(self, rules: List[AlertRule]):
        self.rules = rules
        
    def evaluate_event(self, event_type: str, payload: dict) -> Optional[AnalyticsAlert]:
        """
        Evaluación Inmediata (Event-Driven).
        Por ejemplo: WorkflowStepFailed dispara una alerta CRITICAL inmediata.
        """
        pass
        
    def evaluate_scheduled(self, metric_name: str, current_value: float) -> Optional[AnalyticsAlert]:
        """
        Evaluación Periódica (Scheduled).
        Por ejemplo: Workload > 100 tareas pendientes por más de 24h.
        """
        pass
        
    def evaluate_anomaly(self, metric_name: str, dimension_key: str, anomaly_result: dict) -> Optional[AnalyticsAlert]:
        """
        Evaluación Predictiva (Anomaly).
        Recibe el output de AnomalyDetector y genera una alerta si el riesgo es alto o medio.
        """
        if not anomaly_result.get("is_anomaly"):
            return None
            
        risk = anomaly_result.get("risk_signal")
        confidence = anomaly_result.get("confidence_level")
        details = anomaly_result.get("details", "")
        
        if risk == "AT_RISK" and confidence in ["HIGH", "MEDIUM"]:
            severity = AlertSeverity.CRITICAL if confidence == "HIGH" else AlertSeverity.WARNING
            
            return self._create_or_update_alert(
                alert_key=f"ANOMALY_{metric_name}_{dimension_key}",
                severity=severity,
                message=f"Anomaly detected in {metric_name} ({dimension_key}): {details}"
            )
            
        return None
        
    def evaluate_risk_signal(self, workflow_id: str, risk_signal: str, confidence: str, details: str) -> Optional[AnalyticsAlert]:
        """
        Evaluación Predictiva (SLA Risk).
        Recibe el output de SlaPredictor y genera alerta si el expediente está en riesgo de incumplir SLA.
        """
        if risk_signal == "AT_RISK" and confidence in ["HIGH", "MEDIUM"]:
            severity = AlertSeverity.CRITICAL if confidence == "HIGH" else AlertSeverity.WARNING
            
            return self._create_or_update_alert(
                alert_key=f"SLA_RISK_{workflow_id}",
                severity=severity,
                message=f"SLA at risk for workflow {workflow_id}: {details}"
            )
            
        return None

    def _create_or_update_alert(self, alert_key: str, severity: AlertSeverity, message: str) -> AnalyticsAlert:
        """
        Lógica idempotente para evitar duplicación (QG-B05).
        Si la alerta está OPEN, no crea una nueva, solo actualiza la fecha.
        """
        # En una implementación real, esto consultaría la base de datos para recuperar o crear la alerta.
        # Por ahora devolvemos un objeto mock.
        from datetime import UTC
        return AnalyticsAlert(
            alert_key=alert_key,
            severity=severity,
            status=AlertStatus.OPEN,
            message=message,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC)
        )

