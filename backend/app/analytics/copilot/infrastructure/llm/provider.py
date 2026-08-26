from typing import Protocol
from ...domain.models import GenerativeContext, GeneratedResponse

class LLMProvider(Protocol):
    def generate(self, system_prompt: str, context: GenerativeContext) -> GeneratedResponse:
        """
        Executes a generation request against an external LLM provider.
        Must return a strictly typed GeneratedResponse.
        Should raise appropriate exceptions on failure (timeout, structure mismatch, etc).
        """
        ...
