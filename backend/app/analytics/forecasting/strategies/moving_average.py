from typing import List

class MovingAverageStrategy:
    """
    Calculates the moving average of historical data for forecasting.
    """
    VERSION = "1.0"
    
    @staticmethod
    def forecast(historical_values: List[float], horizon_days: int) -> dict:
        if not historical_values:
            return {
                "predicted_value": 0.0,
                "confidence": "INSUFFICIENT_DATA"
            }
            
        # Basic SMA: simply average the past N values (whatever was provided)
        avg = sum(historical_values) / len(historical_values)
        
        confidence = "LOW"
        if len(historical_values) >= 30:
            confidence = "HIGH"
        elif len(historical_values) >= 7:
            confidence = "MEDIUM"
            
        return {
            "predicted_value": avg,
            "confidence": confidence
        }
