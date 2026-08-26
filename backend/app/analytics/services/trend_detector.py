import numpy as np
from typing import List, Dict, Any

class TrendDetector:
    """
    Detects trends in a series of data points using simple linear regression.
    """
    
    @staticmethod
    def analyze_trend(data_points: List[float]) -> Dict[str, Any]:
        """
        Analyzes an array of data points to detect the trend (UPWARD, DOWNWARD, FLAT).
        Requires at least 3 points for a meaningful, albeit weak, regression.
        """
        if not data_points or len(data_points) < 3:
            return {
                "trend": "UNKNOWN",
                "slope": 0.0,
                "confidence": "INSUFFICIENT_DATA"
            }
            
        x = np.arange(len(data_points))
        y = np.array(data_points)
        
        # Fit linear regression (degree 1)
        # Returns [slope, intercept]
        coeffs = np.polyfit(x, y, 1)
        slope = float(coeffs[0])
        
        # Determine trend direction
        # Threshold for 'flat' can be adjusted based on domain
        threshold = 0.05 * np.mean(y) if np.mean(y) != 0 else 0.05
        
        if slope > threshold:
            trend = "UPWARD"
        elif slope < -threshold:
            trend = "DOWNWARD"
        else:
            trend = "FLAT"
            
        # Confidence based on sample size
        confidence = "LOW"
        if len(data_points) > 10:
            confidence = "HIGH"
        elif len(data_points) > 5:
            confidence = "MEDIUM"
            
        return {
            "trend": trend,
            "slope": slope,
            "confidence": confidence
        }
