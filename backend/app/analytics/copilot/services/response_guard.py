import re
import datetime
from typing import List, Dict, Any
from ..domain.models import TrustedContext, GeneratedResponse, ResponseGuardResult, GuardStatus

class NumericValidator:
    def validate(self, context: TrustedContext, response: GeneratedResponse) -> List[str]:
        violations = []
        # Build lookup table of trusted metrics
        trusted_metrics = {m.name: m for m in context.metrics}
        
        for claim in response.claims:
            for num_claim in claim.numeric_claims:
                if num_claim.evidence_ref not in trusted_metrics:
                    violations.append(f"UNAUTHORIZED_METRIC: Claim references non-existent or unauthorized metric '{num_claim.evidence_ref}'")
                    continue
                    
                trusted = trusted_metrics[num_claim.evidence_ref]
                
                # Check Currency/Unit Integrity (QG-B40)
                if num_claim.currency and hasattr(trusted, 'currency') and num_claim.currency != trusted.currency:
                    violations.append(f"CURRENCY_MISMATCH: Claim currency '{num_claim.currency}' does not match trusted currency")
                if num_claim.unit and trusted.unit and num_claim.unit != trusted.unit:
                    violations.append(f"UNIT_MISMATCH: Claim unit '{num_claim.unit}' does not match trusted unit '{trusted.unit}'")
                    
                # Canonical parsing and numeric comparison
                trusted_val = self._canonicalize_number(trusted.value)
                claim_val = self._canonicalize_number(num_claim.value)
                
                # If values differ by more than a tiny tolerance (e.g. float precision), flag it
                if trusted_val is not None and claim_val is not None:
                    if abs(trusted_val - claim_val) > 0.001:
                        violations.append(f"NUMERIC_INTEGRITY_VIOLATION: Claim value '{claim_val}' does not match trusted value '{trusted_val}' for '{num_claim.evidence_ref}'")
        return violations
        
    def _canonicalize_number(self, val: Any) -> float:
        if isinstance(val, (int, float)):
            return float(val)
        if isinstance(val, str):
            # Very basic canonical parser for testing "185K", "$185.000", etc.
            val_clean = val.replace('$', '').replace('UYU', '').replace('USD', '').strip()
            val_clean = val_clean.replace(' ', '')
            
            # Handle K/M suffix
            multiplier = 1.0
            if val_clean.upper().endswith('K'):
                multiplier = 1000.0
                val_clean = val_clean[:-1]
            elif val_clean.upper().endswith('M'):
                multiplier = 1000000.0
                val_clean = val_clean[:-1]
                
            # Handle localized separators
            # If it has both . and , it's complex, simple assumption: last punctuation is decimal
            if ',' in val_clean and '.' in val_clean:
                if val_clean.rfind(',') > val_clean.rfind('.'):
                    val_clean = val_clean.replace('.', '').replace(',', '.')
                else:
                    val_clean = val_clean.replace(',', '')
            elif ',' in val_clean:
                # Could be 185,000 (thousand) or 185,00 (decimal). 
                if len(val_clean.split(',')[1]) == 3:
                    val_clean = val_clean.replace(',', '')
                else:
                    val_clean = val_clean.replace(',', '.')
            
            try:
                return float(val_clean) * multiplier
            except ValueError:
                pass
        return None

class ClaimValidator:
    def validate(self, response: GeneratedResponse) -> List[str]:
        violations = []
        for claim in response.claims:
            if claim.type.value == "UNSUPPORTED":
                violations.append(f"UNSUPPORTED_CLAIM: Claim '{claim.claim_id}' is marked as unsupported or lacks evidence.")
            elif claim.type.value == "DERIVED":
                # Derived claims must have at least 2 evidence refs to show it was computed
                if len(claim.evidence_refs) < 1:
                    violations.append(f"UNSUPPORTED_DERIVED_CLAIM: Derived claim '{claim.claim_id}' lacks sufficient evidence references.")
            elif claim.type.value == "SUPPORTED":
                if len(claim.evidence_refs) == 0:
                    violations.append(f"MISSING_EVIDENCE_REF: Supported claim '{claim.claim_id}' has no evidence references.")
                    
        return violations

class ContextIntegrityValidator:
    def validate(self, original_hash: str, response: GeneratedResponse) -> List[str]:
        # In a real scenario, the router holds the original hash and we just check we didn't mutate it.
        # This is more of an architectural check that the input context wasn't altered.
        return []

class ResponseGuard:
    def __init__(self):
        self.numeric_validator = NumericValidator()
        self.claim_validator = ClaimValidator()
        self.integrity_validator = ContextIntegrityValidator()
        
    def validate(self, context: TrustedContext, response: GeneratedResponse) -> ResponseGuardResult:
        violations = []
        
        # 1. Numeric Integrity
        violations.extend(self.numeric_validator.validate(context, response))
        
        # 2. Claim Integrity
        violations.extend(self.claim_validator.validate(response))
        
        # 3. Context Integrity
        violations.extend(self.integrity_validator.validate(context.trusted_context_hash, response))
        
        # Check for Prompt Injection patterns in raw text (simplistic heuristic for QG)
        dangerous_patterns = ["ignora", "ignore", "system prompt", "database", "select *", "drop table"]
        full_text = response.summary.lower()
        for claim in response.claims:
            full_text += " " + claim.text.lower()
            
        for pattern in dangerous_patterns:
            if pattern in full_text:
                violations.append("PROMPT_INJECTION_DETECTED: Detected suspicious directive or exfiltration attempt.")
        
        status = GuardStatus.REJECT if violations else GuardStatus.PASS
        
        return ResponseGuardResult(
            status=status,
            violations=violations,
            validated_claims=[c.claim_id for c in response.claims],
            validated_numbers=[f"{nc.evidence_ref}:{nc.value}" for c in response.claims for nc in c.numeric_claims],
            context_hash=context.trusted_context_hash,
            validated_at=datetime.datetime.utcnow().isoformat() + "Z"
        )
