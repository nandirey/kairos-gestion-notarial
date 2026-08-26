from typing import Literal, Dict, Any

HealthStatus = Literal["AT_RISK", "NEUTRAL", "EXCELLENT"]

class CustomerHealthEngine:
    """
    Motor de dominio para evaluar la salud de un cliente.
    Evalúa métricas crudas (SLA compliance, error rate, profit margin) para determinar el estado de salud.
    """

    # Umbrales
    SLA_RISK_THRESHOLD = 0.85
    ERROR_RISK_THRESHOLD = 0.05
    
    SLA_EXCELLENT_THRESHOLD = 0.95
    PROFIT_EXCELLENT_THRESHOLD = 0.20

    @classmethod
    def evaluate(cls, sla_compliance: float, error_rate: float, profit_margin: float) -> HealthStatus:
        """
        Evalúa la salud del cliente basado en métricas agregadas.
        - AT_RISK: SLA Compliance < 85% OR Error Rate > 5%
        - EXCELLENT: SLA Compliance > 95% AND Profit Margin > 20%
        - NEUTRAL: Todo lo demás
        """
        if sla_compliance < cls.SLA_RISK_THRESHOLD or error_rate > cls.ERROR_RISK_THRESHOLD:
            return "AT_RISK"
        
        if sla_compliance > cls.SLA_EXCELLENT_THRESHOLD and profit_margin > cls.PROFIT_EXCELLENT_THRESHOLD:
            return "EXCELLENT"
            
        return "NEUTRAL"
    
    @classmethod
    def get_health_summary(cls, customer_id: str, sla_compliance: float, error_rate: float, profit_margin: float) -> Dict[str, Any]:
        """
        Retorna un resumen de la salud del cliente.
        """
        status = cls.evaluate(sla_compliance, error_rate, profit_margin)
        return {
            "customer_id": customer_id,
            "health_status": status,
            "metrics": {
                "sla_compliance": sla_compliance,
                "error_rate": error_rate,
                "profit_margin": profit_margin
            },
            "reasons": cls._get_reasons(status, sla_compliance, error_rate, profit_margin)
        }
        
    @classmethod
    def _get_reasons(cls, status: HealthStatus, sla: float, err: float, profit: float) -> list:
        reasons = []
        if status == "AT_RISK":
            if sla < cls.SLA_RISK_THRESHOLD:
                reasons.append(f"SLA Compliance ({sla*100:.1f}%) está por debajo del umbral de riesgo (85%).")
            if err > cls.ERROR_RISK_THRESHOLD:
                reasons.append(f"Tasa de error ({err*100:.1f}%) está por encima del umbral de riesgo (5%).")
        elif status == "EXCELLENT":
            reasons.append(f"Alto SLA ({sla*100:.1f}%) y buen margen de rentabilidad ({profit*100:.1f}%).")
        return reasons
