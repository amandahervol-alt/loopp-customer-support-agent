from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime, timezone
import uuid

class UserRecord(BaseModel):
    user_id: str
    name: str
    email: str
    tier: Literal["Starter", "Pro", "Enterprise"]
    contract_status: Literal["active", "expired", "suspended"]
    billing_cycle: Literal["monthly", "annual"]
    max_refund_limit: float
    account_created: str

class TierPolicy(BaseModel):
    tier: Literal["Starter", "Pro", "Enterprise"]
    sla_response_hours: int
    support_channels: List[str]
    max_instant_refund: float
    refund_window_days: int
    auto_escalation_threshold: float
    description: str

class ToolCallRecord(BaseModel):
    tool_id: str = Field(default_factory=lambda: f"call_{uuid.uuid4().hex[:8]}")
    tool_name: str
    arguments: Dict[str, Any]
    result: Optional[Dict[str, Any]] = None
    status: Literal["started", "completed", "failed"] = "started"
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    duration_ms: float = 0.0
    error_message: Optional[str] = None

class ObservabilityTrace(BaseModel):
    trace_id: str = Field(default_factory=lambda: f"tr_{uuid.uuid4().hex[:12]}")
    session_id: str
    query: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    latency_ms: float = 0.0
    tokens_in: int = 0
    tokens_out: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    model: str = "gpt-4o-mini-deterministic"
    tools_called: List[ToolCallRecord] = []
    rag_retrieval_chunks: int = 0
    confidence_score: float = 1.0
    guardrail_triggered: bool = False
    guardrail_reason: Optional[str] = None
    escalated_to_human: bool = False
    escalation_ticket_id: Optional[str] = None

class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: Literal["user", "assistant", "system", "tool"]
    content: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    tool_calls: Optional[List[ToolCallRecord]] = None
    confidence_score: Optional[float] = None
    escalated: bool = False

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    user_id: Optional[str] = "usr_pro_2"
    simulate_tool_failure: bool = False
    force_low_confidence: bool = False

class ChatStreamEvent(BaseModel):
    event: Literal["status", "token", "tool_start", "tool_end", "guardrail", "trace", "done", "error"]
    data: Dict[str, Any]
