from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid

class CopilotResponseEntity(BaseModel):
    response_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    conversation_id: Optional[str] = None
    question: str
    intent: str
    answer: Optional[str] = None
    trusted_context_hash: Optional[str] = None
    query_plan_hash: Optional[str] = None
    metrics_used: List[str] = Field(default_factory=list)
    metric_versions_used: List[int] = Field(default_factory=list)
    renderer: str
    
    # Model Fingerprint
    provider: Optional[str] = None
    model: str
    model_version: Optional[str] = None
    renderer_version: str = "5.2.0"
    prompt_version: Optional[str] = None
    guard_version: str = "1.0"
    generative_context_hash: Optional[str] = None
    
    confidence: Optional[str] = None
    status: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
