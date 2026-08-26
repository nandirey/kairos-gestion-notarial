import asyncio
from app.analytics.services.anomaly_detector import AnomalyDetector
from app.analytics.projections.baselines import AnalyticsBaseline

async def check() -> bool:
    """
    QG: Anomaly Sensitivity
    1. Returns INSUFFICIENT_DATA if sample size < 5
    2. Detects AT_RISK if value > p90 * 1.4
    3. Detects ON_TRACK if value is normal
    """
    baseline = AnalyticsBaseline(
        metric_name="test",
        dimension_key="test",
        average=10.0,
        std_dev=2.0,
        p50=10.0,
        p90=14.0,
        sample_size=3
    )
    
    # 1. Sample size < 5 -> INSUFFICIENT_DATA
    res = AnomalyDetector.evaluate(20.0, baseline)
    if res["confidence_level"] != "INSUFFICIENT_DATA":
        print(f"  [!] Expected INSUFFICIENT_DATA, got {res['confidence_level']}")
        return False
        
    baseline.sample_size = 50 # High confidence
    
    # 2. Value > p90 * 1.4 (14 * 1.4 = 19.6) -> AT_RISK
    res = AnomalyDetector.evaluate(20.0, baseline)
    if not res["is_anomaly"] or res["risk_signal"] != "AT_RISK":
        print("  [!] Failed to detect high anomaly")
        return False
        
    # 3. Normal value -> ON_TRACK
    res = AnomalyDetector.evaluate(10.0, baseline)
    if res["is_anomaly"] or res["risk_signal"] != "ON_TRACK":
        print("  [!] False positive anomaly detected")
        return False
        
    return True
