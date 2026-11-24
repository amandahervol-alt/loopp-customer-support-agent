import pytest
import asyncio
from app.tools.mock_tools import tool_service
from app.rag.vector_engine import rag_engine
from app.agent.orchestrator import agent_orchestrator

def test_verify_user_success():
    res = tool_service.verify_user("usr_pro_2")
    assert res["verified"] is True
    assert res["name"] == "Alex Rivera"
    assert res["tier"] == "Pro"

def test_verify_user_failure_simulation():
    with pytest.raises(RuntimeError):
        tool_service.verify_user("usr_pro_2", simulate_failure=True)

def test_tier_policy_retrieval():
    policy = tool_service.get_tier_policy("Pro")
    assert policy["tier"] == "Pro"
    assert policy["max_instant_refund"] == 250.0
    assert policy["sla_response_hours"] == 4

def test_execute_refund_within_limit():
    res = tool_service.execute_action(
        action_type="issue_refund",
        user_id="usr_pro_2",
        amount=50.0,
        reason="Test refund within policy"
    )
    assert res["action_executed"] is True
    assert res["status"] == "success"
    assert "transaction_id" in res

def test_execute_refund_exceeding_limit_escalates():
    # Pro tier max refund is $250.0. Requesting $350 should trigger deterministic guardrail & ticket
    res = tool_service.execute_action(
        action_type="issue_refund",
        user_id="usr_pro_2",
        amount=350.0,
        reason="Test refund exceeding limit"
    )
    assert res["action_executed"] is False
    assert res["status"] == "escalated_to_human"
    assert "ticket_id" in res

def test_rag_confidence_in_scope():
    chunks, conf, guardrail = rag_engine.retrieve("What is the refund policy for Pro plan?")
    assert len(chunks) > 0
    assert conf > 0.40
    assert guardrail is False

def test_rag_confidence_out_of_scope_guardrail():
    chunks, conf, guardrail = rag_engine.retrieve("Can you give me a recipe for chocolate chip cookies and crypto trading?")
    assert guardrail is True

def test_orchestrator_multi_step_stream():
    async def _runner():
        events = []
        async for event in agent_orchestrator.stream_reasoning_loop(
            query="I need a $45 refund for billing error",
            user_id="usr_pro_2"
        ):
            events.append(event)
        return events

    events = asyncio.run(_runner())
    event_types = [e["event"] for e in events]
    assert "status" in event_types
    assert "tool_start" in event_types
    assert "tool_end" in event_types
    assert "token" in event_types
    assert "trace" in event_types
    assert "done" in event_types
