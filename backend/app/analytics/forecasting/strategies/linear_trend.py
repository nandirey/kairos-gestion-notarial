from typing import List

class LinearTrendStrategy:
    """
    Calculates a linear trend prediction for forecasting.
    Extends the trend from historical points into the future (horizon).
    """
    VERSION = "1.0"
    
    @staticmethod
    def forecast(historical_values: List[float], horizon_days: int) -> dict:
        n = len(historical_values)
        if n < 2:
            return {
                "predicted_value": historical_values[0] if n == 1 else 0.0,
                "confidence": "INSUFFICIENT_DATA"
            }
            
        # Simple Linear Regression (Least Squares)
        x_mean = sum(range(n)) / n
        y_mean = sum(historical_values) / n
        
        num = sum((i - x_mean) * (y - y_mean) for i, y in enumerate(historical_values))
        den = sum((i - x_mean) ** 2 for i in range(n))
        
        slope = num / den if den != 0 else 0
        intercept = y_mean - slope * x_mean
        
        # Predict at index (n - 1 + horizon_days)
        target_x = (n - 1) + horizon_days
        predicted_value = slope * target_x + intercept
        
        # Determine confidence
        confidence = "LOW"
        if n >= 30:
            confidence = "HIGH"
        elif n >= 14:
            confidence = "MEDIUM"
            
        return {
            "predicted_value": max(0.0, predicted_value), # Prevent negative values for standard metrics
            "confidence": confidence
        }
