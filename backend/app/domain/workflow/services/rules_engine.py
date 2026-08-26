from typing import Dict, Any

class RulesEngineAdapter:
    def evaluate(self, condition: str, context_variables: Dict[str, Any]) -> bool:
        """
        Mock simple del Rules Engine para el MVP.
        Ejecuta la condición como si fuera Python puro.
        En producción, esto delegaría a un motor seguro de reglas.
        """
        try:
            # Reemplazar doble comilla por si acaso
            condition = condition.replace('"', "'")
            # Inyectar variables en los locals
            return bool(eval(condition, {}, context_variables))
        except Exception as e:
            print(f"RulesEngine Evaluation Error on '{condition}': {e}")
            return False
