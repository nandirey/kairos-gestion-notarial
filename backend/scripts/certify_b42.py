import asyncio
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scripts.quality_gates import QualityGateRunner
from scripts.quality_gates.qg_b19_forecast_determinism import check as check_determinism
from scripts.quality_gates.qg_b20_horizon_consistency import check as check_horizon
from scripts.quality_gates.qg_b21_future_leakage import check as check_leakage
from scripts.quality_gates.qg_b22_currency_isolation import check as check_currency
from scripts.quality_gates.qg_b23_accuracy_calc import check as check_accuracy
from scripts.quality_gates.qg_b24_replay_determinism import check as check_replay

async def main():
    runner = QualityGateRunner(target_version="B4.2")
    
    runner.add_gate("Forecast Determinism (QG-B19)", check_determinism)
    runner.add_gate("Horizon Consistency (QG-B20)", check_horizon)
    runner.add_gate("No Future-Data Leakage (QG-B21)", check_leakage)
    runner.add_gate("Currency Isolation (QG-B22)", check_currency)
    runner.add_gate("Forecast Accuracy Calc (QG-B23)", check_accuracy)
    runner.add_gate("Replay Determinism & Isolation (QG-B24)", check_replay)
    
    passed = await runner.run_all(output_path="certification_report_B4.2.json")
    
    if not passed:
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
