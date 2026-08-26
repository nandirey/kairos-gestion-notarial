import asyncio
from app.analytics.services.sla_predictor import SlaPredictor

async def check() -> bool:
    """
    QG: Prediction Determinism
    1. 0 tasks completed returns INSUFFICIENT_DATA and risk UNKNOWN
    2. Correct calculation of predicted_total_hours and risk AT_RISK
    """
    # 1. 0 tasks completed
    pred = await SlaPredictor.predict_and_store(
        workflow_id="wf-1",
        workflow_type="TEST",
        tasks_completed=0,
        tasks_total=10,
        elapsed_hours=5.0,
        target_sla_hours=48.0
    )
    if pred.confidence_level != "INSUFFICIENT_DATA" or pred.risk_signal != "UNKNOWN":
        print("  [!] Failed 0 tasks completed logic")
        return False
        
    # 2. AT_RISK calculation (2 tasks in 20 hours -> velocity 10h/task. 10 tasks total -> 100 hours. target 48 -> AT_RISK)
    pred = await SlaPredictor.predict_and_store(
        workflow_id="wf-2",
        workflow_type="TEST",
        tasks_completed=2,
        tasks_total=10,
        elapsed_hours=20.0,
        target_sla_hours=48.0
    )
    if pred.predicted_total_hours != 100.0 or pred.risk_signal != "AT_RISK":
        print(f"  [!] Failed AT_RISK calculation. Got: {pred.predicted_total_hours}h, {pred.risk_signal}")
        return False
        
    return True
