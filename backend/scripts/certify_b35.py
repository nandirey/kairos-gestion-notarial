import asyncio
import sys
import os

# Asegurar que el backend esté en el PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from scripts.quality_gates import QualityGateRunner
from scripts.quality_gates.qg_temporal_integrity import check as check_temporal_integrity
from scripts.quality_gates.qg_financial_determinism import check as check_financial_determinism
from scripts.quality_gates.qg_auditability import check as check_auditability

# En un entorno real se importarían los demás Quality Gates que implementamos en pasos anteriores
# (e ej. Process Mining, Customer Concentration, Currency Safety si existen)
# Para B3.5, estos son los gates mínimos definidos en la especificación.

async def main():
    runner = QualityGateRunner(target_version="B3.5")
    
    # Registrar Quality Gates
    runner.add_gate("Temporal Integrity (ADR-B06)", check_temporal_integrity)
    runner.add_gate("Financial Determinism (QG-B07/09)", check_financial_determinism)
    runner.add_gate("Auditability & Versioning (B3.5)", check_auditability)
    
    # Ejecutar y persistir resultado en certification_report.json
    passed = await runner.run_all(output_path="certification_report_B3.5.json")
    
    if not passed:
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
