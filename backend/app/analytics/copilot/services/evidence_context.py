import hashlib
import json
from datetime import datetime
from typing import List, Dict, Any
from ..domain.models import QueryPlan, TrustedMetric, TrustedContext, Evidence, EvidenceStatus, Confidence, Period

class EvidenceEngine:
    def evaluate(self, metrics_data: List[TrustedMetric]) -> Evidence:
        if not metrics_data:
            return Evidence(status=EvidenceStatus.INSUFFICIENT_DATA, reason="No data returned from Metric Engine", sample_count=0)
            
        total_records = sum(m.provenance.record_count for m in metrics_data)
        if total_records == 0:
            return Evidence(status=EvidenceStatus.INSUFFICIENT_DATA, reason="Empty dataset", sample_count=0)
            
        # Example condition for INVALID (e.g. data is corrupt or completely fails baseline checks)
        # For mock purposes, if we get a specific mock flag we could return INVALID. 
        # But for now, we'll assume valid if there's records, except if total_records is negative.
        if total_records < 0:
            return Evidence(status=EvidenceStatus.INVALID, reason="Corrupt negative records", sample_count=0)
            
        if total_records < 10:
            return Evidence(status=EvidenceStatus.VALID, confidence=Confidence.LOW, sample_count=total_records)
            
        return Evidence(status=EvidenceStatus.VALID, confidence=Confidence.HIGH, sample_count=total_records)

class TrustedContextBuilder:
    def build(self, plan: QueryPlan, metrics: List[TrustedMetric], evidence: Evidence) -> TrustedContext:
        context = TrustedContext(
            context_version=1,
            generated_at=datetime.utcnow().isoformat() + "Z",
            intent=plan.intent.value,
            period=Period(**{"from": "2026-07-01", "to": "2026-07-31"}), # Mock parsing for simplicity
            dimensions={d: "COMPRAVENTA" for d in plan.dimensions}, # Mock values
            metrics=metrics,
            metric_versions=sorted(list(set(m.version for m in metrics))),
            evidence=evidence
        )
        context.trusted_context_hash = self._calculate_hash(context)
        return context
        
    def _calculate_hash(self, context: TrustedContext) -> str:
        # Canonical serialization excluding 'generated_at' and 'trusted_context_hash'
        metrics_repr = []
        for m in sorted(context.metrics, key=lambda x: x.name):
            metrics_repr.append({
                "name": m.name,
                "unit": m.unit,
                "value": float(m.value) if isinstance(m.value, (int, float)) else m.value,
                "version": m.version
            })
            
        canonical_dict = {
            "context_version": context.context_version,
            "dimensions": dict(sorted(context.dimensions.items())),
            "evidence": {
                "confidence": context.evidence.confidence.value if context.evidence.confidence else None,
                "sample_count": context.evidence.sample_count,
                "status": context.evidence.status.value
            },
            "intent": context.intent,
            "metric_versions": context.metric_versions,
            "metrics": metrics_repr,
            "period": {
                "from": context.period.from_date,
                "to": context.period.to_date
            }
        }
        
        # Serialize canonically: sort keys, remove whitespace between separators
        canonical_json = json.dumps(canonical_dict, sort_keys=True, separators=(',', ':'))
        return "sha256:" + hashlib.sha256(canonical_json.encode('utf-8')).hexdigest()
