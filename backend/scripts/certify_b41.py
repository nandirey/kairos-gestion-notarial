import asyncio
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scripts.quality_gates import QualityGateRunner
from scripts.quality_gates.qg_b16_baseline import check as check_baseline
from scripts.quality_gates.qg_b17_anomaly import check as check_anomaly
from scripts.quality_gates.qg_b18_prediction import check as check_prediction

async def main():
    runner = QualityGateRunner(target_version="B4.1")
    
    runner.add_gate("Baseline Stability (QG-B16)", check_baseline)
    runner.add_gate("Anomaly Sensitivity (QG-B17)", check_anomaly)
    runner.add_gate("Prediction Determinism (QG-B18)", check_prediction)
    
    passed = await runner.run_all(output_path="certification_report_B4.1.json")
    
    if not passed:
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
