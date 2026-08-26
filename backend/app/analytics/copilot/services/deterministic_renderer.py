from ..domain.models import Intent, TrustedContext

class DeterministicRenderer:
    def render(self, intent: Intent, context: TrustedContext) -> str:
        if context.evidence.status == "INSUFFICIENT_DATA":
            return "No hay datos suficientes para responder a esta consulta."
            
        # Basic template engine for B5.0
        metrics_text = []
        for m in context.metrics:
            metrics_text.append(f"{m.name}: {m.value} {m.provenance.unit} (basado en {m.provenance.record_count} registros)")
            
        if intent == Intent.FINANCIAL:
            return f"Análisis Financiero:\n" + "\n".join(metrics_text)
        elif intent == Intent.PERFORMANCE:
            return f"Análisis de Productividad:\n" + "\n".join(metrics_text)
        elif intent == Intent.OPERATIONS:
            return f"Análisis Operativo:\n" + "\n".join(metrics_text)
        elif intent == Intent.RISK:
            return f"Análisis de Riesgo:\n" + "\n".join(metrics_text)
        elif intent == Intent.FORECAST:
            return f"Pronóstico:\n" + "\n".join(metrics_text)
            
        return "Respuesta generada a partir del contexto de confianza:\n" + "\n".join(metrics_text)
