from typing import List

class SeasonalBaselineStrategy:
    """
    Calculates a seasonal prediction for forecasting.
    Expects data that has some periodic pattern (e.g. weekly).
    """
    VERSION = "1.0"
    
    @staticmethod
    def forecast(historical_values: List[float], horizon_days: int) -> dict:
        n = len(historical_values)
        if n < 7:
            return {
                "predicted_value": sum(historical_values)/n if n > 0 else 0.0,
                "confidence": "INSUFFICIENT_DATA"
            }
            
        # Basic Weekly Seasonality (assuming 7-day period)
        # Predict based on the same day of the week from the historical data
        # target_index = n - 1 + horizon_days
        # look back exactly multiples of 7 days
        
        target_day_index = (n - 1 + horizon_days) % 7
        
        # Average all historical values that fall on this day of the week
        # Assuming the historical values are ordered chronologically ending at today
        # today's index is (n-1). 
        # day of week offset = index % 7
        
        matching_values = []
        for i, val in enumerate(historical_values):
            if i % 7 == target_day_index:
                matching_values.append(val)
                
        if not matching_values:
            # Fallback to SMA if we couldn't match (shouldn't happen with n >= 7)
            avg = sum(historical_values) / n
        else:
            avg = sum(matching_values) / len(matching_values)
            
        confidence = "LOW"
        if len(matching_values) >= 4: # At least 4 weeks of data
            confidence = "HIGH"
        elif len(matching_values) >= 2:
            confidence = "MEDIUM"
            
        return {
            "predicted_value": avg,
            "confidence": confidence
        }
