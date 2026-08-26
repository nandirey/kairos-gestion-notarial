from typing import Dict, Any, Union
from ..domain.models import Intent, ResponseStatus, CopilotResponseDto, GeneratedResponse
from ..persistence.copilot_response import CopilotResponseEntity
from ..services.parser_planner import QuestionParser, QueryPlanner, QueryPlanValidator
from ..services.evidence_context import EvidenceEngine, TrustedContextBuilder
from ..services.generative_projector import GenerativeContextProjector
from ..services.deterministic_renderer import DeterministicRenderer
from ..services.response_guard import ResponseGuard
from ..infrastructure.llm.provider import LLMProvider

class MockMetricEngine:
    def execute(self, plan):
        from ..domain.models import TrustedMetric, EvidenceProvenance
        metrics = []
        for m in plan.metrics:
            metrics.append(TrustedMetric(
                name=m,
                value=185000.0,
                unit="UYU",
                version=1,
                provenance=EvidenceProvenance(
                    metric_name=m,
                    metric_version=1,
                    source_projection="MockProjection",
                    period_from="2026-07-01",
                    period_to="2026-07-31",
                    unit="UYU",
                    record_count=42
                )
            ))
        return metrics

class CopilotRouter:
    def __init__(self):
        self.parser = QuestionParser()
        self.planner = QueryPlanner()
        self.validator = QueryPlanValidator()
        self.metric_engine = MockMetricEngine()
        self.evidence_engine = EvidenceEngine()
        self.context_builder = TrustedContextBuilder()
        self.projector = GenerativeContextProjector()
        self.deterministic_renderer = DeterministicRenderer()
        
        # New Generative Components
        self.renderer_mode = "GENERATIVE"
        self.llm_provider: LLMProvider = None # Injected
        self.guard = ResponseGuard()
        
    def ask(self, question: str) -> CopilotResponseDto:
        try:
            intent, entities, possible_intents = self.parser.parse(question)
            
            if intent == Intent.AMBIGUOUS_INTENT:
                return CopilotResponseDto(status=ResponseStatus.AMBIGUOUS_INTENT, response_text="Ambiguous", possible_intents=possible_intents)
                
            plan = self.planner.build_plan(intent, entities)
            
            if not self.validator.validate(plan):
                return CopilotResponseDto(status=ResponseStatus.REJECTED, reason="INVALID_QUERY")
                
            raw_metrics = self.metric_engine.execute(plan)
            evidence = self.evidence_engine.evaluate(raw_metrics)
            
            if evidence.status in ["INVALID", "INCONSISTENT"]:
                return CopilotResponseDto(status=ResponseStatus.REJECTED, reason="INVALID_EVIDENCE")
                
            if evidence.status == "INSUFFICIENT_DATA":
                return CopilotResponseDto(status=ResponseStatus.INSUFFICIENT_DATA, response_text="Insufficient data", query_plan_hash=plan.query_plan_hash)
                
            context = self.context_builder.build(plan, raw_metrics, evidence)
            
            # Rendering Strategy
            if self.renderer_mode == "GENERATIVE" and self.llm_provider:
                try:
                    # 7. Project to GenerativeContext (Data Minimization)
                    gen_ctx = self.projector.project(context)
                    
                    system_prompt = "You are KAIROS Generative Renderer. Interpret the context strictly."
                    
                    # 8. Execute Untrusted LLM Provider
                    gen_resp = self.llm_provider.generate(system_prompt, gen_ctx)
                    
                    # 9. Guard validation
                    guard_result = self.guard.validate(context, gen_resp)
                    
                    if guard_result.status.value == "REJECT":
                        # FALLBACK to Deterministic
                        response_text = self.deterministic_renderer.render(intent, context)
                        return CopilotResponseDto(
                            status=ResponseStatus.FALLBACK,
                            reason=f"GENERATION_REJECTED: {', '.join(guard_result.violations)}",
                            response_text=response_text,
                            confidence=evidence.confidence,
                            trusted_context_hash=context.trusted_context_hash,
                            generative_context_hash=gen_ctx.generative_context_hash,
                            query_plan_hash=plan.query_plan_hash
                        )
                    else:
                        response_text = gen_resp.summary 
                        return CopilotResponseDto(
                            status=ResponseStatus.ANSWERED,
                            response_text=response_text,
                            confidence=evidence.confidence,
                            trusted_context_hash=context.trusted_context_hash,
                            generative_context_hash=gen_ctx.generative_context_hash,
                            query_plan_hash=plan.query_plan_hash
                        )
                except Exception as e:
                    # LLM Failure Isolation (QG-B41 / QG-B50) -> Fallback
                    response_text = self.deterministic_renderer.render(intent, context)
                    return CopilotResponseDto(
                        status=ResponseStatus.FALLBACK,
                        reason="LLM_UNAVAILABLE",
                        response_text=response_text,
                        confidence=evidence.confidence,
                        trusted_context_hash=context.trusted_context_hash,
                        query_plan_hash=plan.query_plan_hash
                    )
            
            # Standard Deterministic Rendering
            response_text = self.deterministic_renderer.render(intent, context)
            
            return CopilotResponseDto(
                status=ResponseStatus.ANSWERED,
                response_text=response_text,
                confidence=evidence.confidence,
                trusted_context_hash=context.trusted_context_hash,
                query_plan_hash=plan.query_plan_hash
            )
        except Exception as e:
            return CopilotResponseDto(status=ResponseStatus.SYSTEM_ERROR, reason=str(e))
