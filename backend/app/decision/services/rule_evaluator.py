import uuid
from typing import Dict, Any, List
from ..domain.models import DecisionContext, DecisionPolicy, DecisionResult, RuleEvaluation, BusinessRule

class RuleEvaluator:
    def __init__(self):
        # Enforces restricted DSL (no eval, no execution)
        pass
        
    def evaluate(self, policy: DecisionPolicy, context: DecisionContext) -> DecisionResult:
        if not context.context_hash:
            context.context_hash = context.calculate_hash()
        if not policy.policy_hash:
            policy.policy_hash = policy.calculate_hash()
            
        evaluations = []
        matched_rule = None
        
        # Sort rules by priority (highest first)
        sorted_rules = sorted(policy.rules, key=lambda x: x.priority, reverse=True)
        
        for rule in sorted_rules:
            # Check temporal validity (if we had datetime logic here, we'd check effective_from/to)
            
            is_match = self._evaluate_condition(rule.condition, context)
            
            evaluation = RuleEvaluation(
                rule_id=rule.rule_id,
                rule_version=rule.version,
                matched=is_match,
                conditions_evaluated=rule.condition,
                evidence_refs=[{"source_refs": context.source_refs}]
            )
            evaluations.append(evaluation)
            
            if is_match:
                matched_rule = rule
                if policy.priority_strategy == "FIRST_MATCH":
                    break
                    
        outcome = matched_rule.outcome if matched_rule else "NO_MATCH"
        actions = matched_rule.actions if matched_rule else []
        
        result = DecisionResult(
            decision_id=f"dec-{uuid.uuid4().hex[:8]}",
            outcome=outcome,
            actions=actions,
            rule_evaluations=evaluations,
            context_hash=context.context_hash,
            policy_hash=policy.policy_hash
        )
        result.decision_hash = result.calculate_hash()
        return result

    def _evaluate_condition(self, condition: Dict[str, Any], context: DecisionContext) -> bool:
        """
        Parses a strictly limited DSL JSON structure.
        Never uses eval() or arbitrary code execution.
        """
        if not condition:
            return True
            
        if "all" in condition:
            return all(self._evaluate_condition(c, context) for c in condition["all"])
            
        if "any" in condition:
            return any(self._evaluate_condition(c, context) for c in condition["any"])
            
        # Leaf condition: { "fact": "sla_risk", "operator": ">=", "value": 0.8 }
        if "fact" in condition:
            fact_name = condition["fact"]
            operator = condition.get("operator", "==")
            target_value = condition.get("value")
            
            # Resolve value from context (facts or signals)
            actual_value = context.facts.get(fact_name)
            if actual_value is None:
                actual_value = context.signals.get(fact_name)
                
            if actual_value is None:
                return False # Missing fact/signal -> evaluates to False safely
                
            # Deterministic operators
            try:
                if operator == "==":
                    return actual_value == target_value
                elif operator == "!=":
                    return actual_value != target_value
                elif operator == ">":
                    return float(actual_value) > float(target_value)
                elif operator == ">=":
                    return float(actual_value) >= float(target_value)
                elif operator == "<":
                    return float(actual_value) < float(target_value)
                elif operator == "<=":
                    return float(actual_value) <= float(target_value)
                elif operator == "IN":
                    return actual_value in target_value
                elif operator == "NOT_IN":
                    return actual_value not in target_value
                else:
                    return False
            except (ValueError, TypeError):
                # Type mismatch safely evaluates to False
                return False
                
        return False
