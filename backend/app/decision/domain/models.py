import json
import hashlib
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

# Decision Context

class DecisionSubject(BaseModel):
    entity_type: str
    entity_id: str

class DecisionContext(BaseModel):
    context_version: int = 1
    decision_type: str
    subject: DecisionSubject
    facts: Dict[str, Any]
    signals: Dict[str, Any]
    policy_scope: str
    effective_at: str
    source_refs: List[str]
    context_hash: Optional[str] = None
    
    def calculate_hash(self) -> str:
        d = {
            "decision_type": self.decision_type,
            "subject": {"type": self.subject.entity_type, "id": self.subject.entity_id},
            "facts": dict(sorted(self.facts.items())),
            "signals": dict(sorted(self.signals.items())),
            "policy_scope": self.policy_scope
        }
        canonical = json.dumps(d, sort_keys=True, separators=(',', ':'))
        return "sha256:" + hashlib.sha256(canonical.encode('utf-8')).hexdigest()

# Policy & Rules

class BusinessRule(BaseModel):
    rule_id: str
    rule_name: str
    version: int
    priority: int
    status: str = "ACTIVE"
    effective_from: Optional[str] = None
    effective_to: Optional[str] = None
    condition: Dict[str, Any] # DSL payload
    outcome: str
    actions: List[Dict[str, Any]] = Field(default_factory=list)
    justification: str
    definition_hash: Optional[str] = None
    
    def calculate_hash(self) -> str:
        d = {
            "rule_id": self.rule_id,
            "version": self.version,
            "priority": self.priority,
            "condition": self.condition,
            "outcome": self.outcome,
            "actions": self.actions
        }
        canonical = json.dumps(d, sort_keys=True, separators=(',', ':'))
        return "sha256:" + hashlib.sha256(canonical.encode('utf-8')).hexdigest()

class DecisionPolicy(BaseModel):
    policy_id: str
    version: int
    scope: str
    effective_from: Optional[str] = None
    effective_to: Optional[str] = None
    priority_strategy: str = "FIRST_MATCH"
    rules: List[BusinessRule]
    policy_hash: Optional[str] = None
    
    def calculate_hash(self) -> str:
        rule_hashes = [r.definition_hash or r.calculate_hash() for r in self.rules]
        d = {
            "policy_id": self.policy_id,
            "version": self.version,
            "strategy": self.priority_strategy,
            "rules": rule_hashes
        }
        canonical = json.dumps(d, sort_keys=True, separators=(',', ':'))
        return "sha256:" + hashlib.sha256(canonical.encode('utf-8')).hexdigest()

# Results

class RuleEvaluation(BaseModel):
    rule_id: str
    rule_version: int
    matched: bool
    conditions_evaluated: Dict[str, Any]
    evidence_refs: List[Dict[str, Any]] = Field(default_factory=list)

class DecisionResult(BaseModel):
    decision_id: str
    outcome: str
    actions: List[Dict[str, Any]] = Field(default_factory=list)
    rule_evaluations: List[RuleEvaluation]
    context_hash: str
    policy_hash: str
    decision_hash: Optional[str] = None
    
    def calculate_hash(self) -> str:
        d = {
            "decision_id": self.decision_id,
            "outcome": self.outcome,
            "context_hash": self.context_hash,
            "policy_hash": self.policy_hash
        }
        canonical = json.dumps(d, sort_keys=True, separators=(',', ':'))
        return "sha256:" + hashlib.sha256(canonical.encode('utf-8')).hexdigest()
