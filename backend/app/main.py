from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
import json
import asyncio
from app.models.schemas import ChatRequest
from app.agent.orchestrator import agent_orchestrator
from app.tools.mock_tools import MOCK_USERS, TIER_POLICIES

app = FastAPI(
    title="Loopp Customer Support AI Agent API",
    description="Fullstack Customer Support AI Agent with autonomous tool orchestration, confidence guardrails, and real-time observability.",
    version="1.0.0"
)

# Enable CORS for Next.js / React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "service": "Loopp Customer Support AI Agent API",
        "status": "online",
        "documentation": "/docs",
        "health_check": "/api/health",
        "endpoints": {
            "chat_stream": "POST /api/chat/stream",
            "mock_users": "GET /api/users",
            "tier_policies": "GET /api/policies",
            "session_traces": "GET /api/traces/{session_id}"
        }
    }

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "Loopp Customer Support AI Agent",
        "version": "1.0.0"
    }

@app.get("/api/users")
async def get_mock_users():
    """Returns available mock user accounts for quick testing in UI."""
    return list(MOCK_USERS.values())

@app.get("/api/policies")
async def get_mock_policies():
    """Returns tier policies for reference."""
    return list(TIER_POLICIES.values())

@app.post("/api/chat/stream")
async def stream_chat(request: ChatRequest):
    """
    Server-Sent Events (SSE) endpoint providing real-time streaming:
    - Tool execution step updates (verify_user, get_tier_policy, execute_action)
    - Confidence guardrail alerts
    - Token generation
    - Full Observability trace (latency, tokens, cost)
    """
    async def event_generator():
        try:
            async for event in agent_orchestrator.stream_reasoning_loop(
                query=request.message,
                session_id=request.session_id,
                user_id=request.user_id,
                simulate_tool_failure=request.simulate_tool_failure,
                force_low_confidence=request.force_low_confidence
            ):
                event_type = event.get("event", "message")
                data_str = json.dumps(event.get("data", {}))
                yield f"event: {event_type}\ndata: {data_str}\n\n"
                await asyncio.sleep(0.04)  # Smooth streaming pacing
        except Exception as e:
            err_data = json.dumps({"error": str(e)})
            yield f"event: error\ndata: {err_data}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

@app.get("/api/traces/{session_id}")
async def get_session_traces(session_id: str):
    """Fetches observability traces for a specific session."""
    session = agent_orchestrator.sessions.get(session_id)
    if not session:
        return []
    return [t.model_dump() for t in session.traces]
