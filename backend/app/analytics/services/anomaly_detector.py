from typing import Optional, Dict, Any
from app.analytics.projections.baselines import AnalyticsBaseline

class AnomalyDetector:
    """
    Evaluates new metric values against established baselines to detect anomalies.
    """
    
    @staticmethod
    def evaluate(value: float, baseline: AnalyticsBaseline) -> Dict[str, Any]:
        """
        Evaluates a value against its baseline and returns a risk signal and confidence.
        
        Rules:
        - If value > baseline.p90 * 1.4: High anomaly (AT_RISK, HIGH confidence)
        - If value > baseline.average * 1.2: Medium anomaly (AT_RISK, MEDIUM confidence)
        - Otherwise: Normal (ON_TRACK)
        """
        result = {
            "is_anomaly": False,
            "risk_signal": "ON_TRACK",
            "confidence_level": "LOW",
            "details": f"Value {value:.2f} is within normal bounds"
        }
        
        # We need a minimum sample size to be confident in anomalies
        confidence = "LOW"
        if baseline.sample_size > 30:
            confidence = "HIGH"
        elif baseline.sample_size > 10:
            confidence = "MEDIUM"
            
        if baseline.sample_size < 5:
            result["confidence_level"] = "INSUFFICIENT_DATA"
            result["details"] = "Baseline sample size too small for reliable detection"
            return result
            
        # Check against P90 first (strongest signal)
        if baseline.p90 and value > (baseline.p90 * 1.4):
            result.update({
                "is_anomaly": True,
                "risk_signal": "AT_RISK",
                "confidence_level": confidence,
                "details": f"Value {value:.2f} significantly exceeds P90 threshold ({baseline.p90:.2f})"
            })
            return result
            
        # Check against Average (softer signal)
        if value > (baseline.average * 1.2):
            result.update({
                "is_anomaly": True,
                "risk_signal": "AT_RISK",
                "confidence_level": "MEDIUM" if confidence == "HIGH" else "LOW",
                "details": f"Value {value:.2f} exceeds average threshold ({baseline.average:.2f})"
            })
            return result
            
        return result
