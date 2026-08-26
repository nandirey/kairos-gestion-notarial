from typing import Callable, Awaitable, List, Tuple
import traceback
import json
from datetime import datetime

class QualityGateRunner:
    def __init__(self, target_version: str):
        self.target_version = target_version
        self.gates: List[Tuple[str, Callable[[], Awaitable[bool]]]] = []
        
    def add_gate(self, name: str, check_func: Callable[[], Awaitable[bool]]):
        self.gates.append((name, check_func))
        
    async def run_all(self, output_path: str = "certification_report.json") -> bool:
        print(f"\n[*] Iniciando Certificacion de KAIROS Analytics - Version {self.target_version}")
        print("="*60)
        
        all_passed = True
        results = []
        
        for name, func in self.gates:
            print(f"[*] Corriendo QG: {name}... ", end="", flush=True)
            try:
                passed = await func()
                if passed:
                    print("PASS")
                else:
                    print("FAIL")
                    all_passed = False
                    
                results.append({"gate": name, "status": "PASS" if passed else "FAIL"})
            except Exception as e:
                print(f"[ERROR]: {str(e)}")
                # traceback.print_exc()
                all_passed = False
                results.append({"gate": name, "status": "ERROR", "error": str(e)})

        print("="*60)
        if all_passed:
            print(f"[SUCCESS] CERTIFICACION EXITOSA: ANALYTICS_{self.target_version.replace('.','')}_CLEAR")
        else:
            print("[FAIL] CERTIFICACION FALLIDA. Se requieren correcciones.")
            
        report = {
            "version": self.target_version,
            "timestamp": datetime.utcnow().isoformat(),
            "certification": f"ANALYTICS_{self.target_version.replace('.','')}_CLEAR" if all_passed else "FAILED",
            "gates": results
        }
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
            
        print(f"[INFO] Reporte guardado en: {output_path}\n")
        return all_passed
