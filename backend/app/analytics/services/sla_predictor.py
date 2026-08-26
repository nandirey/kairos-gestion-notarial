from datetime import datetime, UTC
from sqlalchemy import select
from app.infrastructure.database.session import async_session_maker
from app.analytics.projections.sla_predictions import AnalyticsSlaPrediction

class SlaPredictor:
    """
    Predicts whether a workflow will meet its SLA, producing a risk signal.
    """
    
    @staticmethod
    async def predict_and_store(
        workflow_id: str,
        workflow_type: str,
        tasks_completed: int,
        tasks_total: int,
        elapsed_hours: float,
        target_sla_hours: float
    ) -> AnalyticsSlaPrediction:
        """
        Calculates SLA prediction and stores it as a snapshot.
        Method v1: simple_average velocity
        """
        velocity_method = "v1=simple_average"
        
        # Determine confidence based on completed tasks
        confidence = "INSUFFICIENT_DATA"
        if tasks_completed > 5:
            confidence = "HIGH"
        elif tasks_completed >= 3:
            confidence = "MEDIUM"
        elif tasks_completed > 0:
            confidence = "LOW"
            
        # If no tasks completed, we can't project based on velocity
        if tasks_completed == 0:
            predicted_remaining = 0.0
            predicted_total = 0.0
            risk = "UNKNOWN"
        else:
            velocity = elapsed_hours / tasks_completed  # hours per task
            predicted_remaining = velocity * (tasks_total - tasks_completed)
            predicted_total = elapsed_hours + predicted_remaining
            
            # Evaluate risk
            if predicted_total > (target_sla_hours * 1.1): # 10% buffer
                risk = "AT_RISK"
            elif predicted_total <= target_sla_hours:
                risk = "ON_TRACK"
            else:
                risk = "WARNING"
                
        snapshot = AnalyticsSlaPrediction(
            workflow_id=workflow_id,
            workflow_type=workflow_type,
            snapshot_date=datetime.now(UTC),
            tasks_completed=tasks_completed,
            tasks_total=tasks_total,
            elapsed_hours=elapsed_hours,
            predicted_remaining_hours=predicted_remaining,
            predicted_total_hours=predicted_total,
            target_sla_hours=target_sla_hours,
            confidence_level=confidence,
            risk_signal=risk,
            velocity_method=velocity_method
        )
        
        async with async_session_maker() as session:
            session.add(snapshot)
            await session.commit()
            
        return snapshot
