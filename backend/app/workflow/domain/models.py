import hashlib
import json
from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class NodeExecutionMode(str, Enum):
    PURE = "PURE"
    EFFECTFUL = "EFFECTFUL"
    CONTROL = "CONTROL"

class NodeType(str, Enum):
    VALIDATE = "VALIDATE"
    DECISION = "DECISION"
    ACTION = "ACTION"
    WAIT = "WAIT"
    END = "END"

    @property
    def mode(self) -> NodeExecutionMode:
        mapping = {
            NodeType.VALIDATE: NodeExecutionMode.PURE,
            NodeType.DECISION: NodeExecutionMode.PURE,
            NodeType.ACTION: NodeExecutionMode.EFFECTFUL,
            NodeType.WAIT: NodeExecutionMode.CONTROL,
            NodeType.END: NodeExecutionMode.CONTROL,
        }
        return mapping[self]

class WorkflowNode(BaseModel):
    id: str
    type: NodeType
    
    # Cada nodo define el siguiente nodo explícitamente (o implícitamente por reglas en DECISION)
    next: Optional[str] = None

class ValidateNode(WorkflowNode):
    type: NodeType = NodeType.VALIDATE
    schema_required: Dict[str, Any]

class DecisionNode(WorkflowNode):
    type: NodeType = NodeType.DECISION
    decision_policy: str
    on: Dict[str, str] # e.g. {"YES": "NODE-4", "NO": "NODE-3"}

class ActionNode(WorkflowNode):
    type: NodeType = NodeType.ACTION
    action: Dict[str, Any] # e.g. {"intent": "CREATE_DOCUMENT", "resource": "EXPEDIENTE_DOCUMENTS"}

class WaitNode(WorkflowNode):
    type: NodeType = NodeType.WAIT
    wait_for_event: str
    timeout_seconds: Optional[int] = None
    timeout_next: Optional[str] = None

class EndNode(WorkflowNode):
    type: NodeType = NodeType.END

class WorkflowDefinition(BaseModel):
    tenant_id: str
    workflow_id: str
    name: str

class WorkflowVersion(BaseModel):
    tenant_id: str
    workflow_id: str
    version: str
    status: str # DRAFT, PUBLISHED, DEPRECATED
    nodes: List[Dict[str, Any]] # Raw JSON definition of nodes
    
    def generate_definition_hash(self) -> str:
        data = f"{self.tenant_id}:{self.workflow_id}:{self.version}:{json.dumps(self.nodes, sort_keys=True)}"
        return f"wdef:{hashlib.sha256(data.encode('utf-8')).hexdigest()}"

class InstanceState(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    WAITING = "WAITING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class WorkflowInstance(BaseModel):
    tenant_id: str
    instance_id: str
    workflow_id: str
    version: str
    workflow_definition_hash: str
    status: InstanceState = InstanceState.PENDING
    context: Dict[str, Any] = Field(default_factory=dict)
    
    def generate_instance_hash(self) -> str:
        data = f"{self.instance_id}:{self.workflow_definition_hash}:{json.dumps(self.context, sort_keys=True)}"
        return f"winst:{hashlib.sha256(data.encode('utf-8')).hexdigest()}"

class NodeExecutionState(str, Enum):
    PENDING = "PENDING"
    EXECUTING = "EXECUTING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    WAITING = "WAITING"

class NodeExecutionEvent(BaseModel):
    event_id: str
    execution_id: str
    status: NodeExecutionState
    timestamp: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    
class NodeExecution(BaseModel):
    execution_id: str
    instance_id: str
    node_id: str
    node_type: NodeType
    status: NodeExecutionState = NodeExecutionState.PENDING
    input_data: Dict[str, Any] = Field(default_factory=dict)
    output_data: Optional[Dict[str, Any]] = None
    
    events: List[NodeExecutionEvent] = Field(default_factory=list) # Append-oriented persistence
    
    previous_node_execution_hash: Optional[str] = None
    
    def generate_execution_hash(self, instance_hash: str) -> str:
        data = f"{self.execution_id}:{self.node_id}:{instance_hash}:{self.previous_node_execution_hash or 'ROOT'}:{json.dumps(self.input_data, sort_keys=True)}"
        return f"wexec:{hashlib.sha256(data.encode('utf-8')).hexdigest()}"
