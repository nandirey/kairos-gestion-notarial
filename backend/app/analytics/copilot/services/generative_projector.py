import hashlib
import json
from typing import Dict, Any
from ..domain.models import TrustedContext, GenerativeContext

class GenerativeContextProjector:
    """
    Implements ADR-B5-03: External AI Data Boundary.
    Strips the TrustedContext down to the bare minimum required for the LLM to interpret metrics.
    Ensures PII, Internal IDs, and internal audit metadata are not exposed to the Provider.
    """
    
    def project(self, trusted_context: TrustedContext) -> GenerativeContext:
        metrics_proj = []
        for m in trusted_context.metrics:
            # We explicitly allow name, value, unit, version.
            # We strip deep provenance details, but keep enough for the LLM to understand context.
            metrics_proj.append({
                "name": m.name,
                "value": m.value,
                "unit": m.unit,
                "version": m.version
            })
            
        evidence_proj = {
            "status": trusted_context.evidence.status.value,
            "confidence": trusted_context.evidence.confidence.value if trusted_context.evidence.confidence else None,
            "sample_count": trusted_context.evidence.sample_count
        }
        
        gen_ctx = GenerativeContext(
            intent=trusted_context.intent,
            period=trusted_context.period,
            dimensions=trusted_context.dimensions, # Assuming dimensions are aggregate grouping (e.g. "COMPRAVENTA"), not PII
            metrics=metrics_proj,
            evidence=evidence_proj
        )
        
        gen_ctx.generative_context_hash = self._calculate_hash(gen_ctx)
        return gen_ctx
        
    def _calculate_hash(self, ctx: GenerativeContext) -> str:
        canonical_dict = {
            "dimensions": dict(sorted(ctx.dimensions.items())),
            "evidence": ctx.evidence,
            "intent": ctx.intent,
            "metrics": sorted(ctx.metrics, key=lambda x: x["name"]),
            "period": {
                "from": ctx.period.from_date,
                "to": ctx.period.to_date
            }
        }
        
        canonical_json = json.dumps(canonical_dict, sort_keys=True, separators=(',', ':'))
        return "sha256:" + hashlib.sha256(canonical_json.encode('utf-8')).hexdigest()
