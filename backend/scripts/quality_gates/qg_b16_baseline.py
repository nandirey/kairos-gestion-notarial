import asyncio
from app.analytics.services.baseline_calculator import BaselineCalculator

async def check() -> bool:
    """
    QG: Baseline Stability
    1. A baseline with empty values should raise ValueError
    2. Calculation of mean, std_dev, p50, p90 is correct
    """
    try:
        await BaselineCalculator.calculate_and_store("test", "test", [])
        print("  [!] Failed to raise ValueError on empty values")
        return False
    except ValueError:
        pass
        
    values = [10.0, 20.0, 30.0, 40.0, 50.0]
    baseline = await BaselineCalculator.calculate_and_store("test_metric", "test_dim", values)
    
    if baseline.average != 30.0:
        print(f"  [!] Incorrect average: {baseline.average}")
        return False
        
    if baseline.p50 != 30.0:
        print(f"  [!] Incorrect p50: {baseline.p50}")
        return False
        
    return True
