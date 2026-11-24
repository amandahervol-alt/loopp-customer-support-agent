import time
import uuid
import re
from typing import AsyncGenerator, Dict, Any, List, Optional
from app.models.schemas import (
    ToolCallRecord, ObservabilityTrace, ChatMessage, ChatStreamEvent
)
from app.tools.mock_tools import tool_service
from app.rag.vector_engine import rag_engine

class SessionMemory:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.messages: List[ChatMessage] = []
        self.user_id: str = "usr_pro_2"
        self.user_profile: Optional[Dict[str, Any]] = None
        self.traces: List[ObservabilityTrace] = []

class AgentOrchestrator:
    def __init__(self):
        self.sessions: Dict[str, SessionMemory] = {}

    def get_or_create_session(self, session_id: Optional[str] = None, user_id: Optional[str] = None) -> SessionMemory:
        sid = session_id or f"sess_{uuid.uuid4().hex[:8]}"
        if sid not in self.sessions:
            self.sessions[sid] = SessionMemory(session_id=sid)
            if user_id:
                self.sessions[sid].user_id = user_id
        elif user_id:
            self.sessions[sid].user_id = user_id
        return self.sessions[sid]

    async def stream_reasoning_loop(
        self,
        query: str,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        simulate_tool_failure: bool = False,
        force_low_confidence: bool = False
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Autonomous Multi-Step Reasoning Loop with SSE streaming:
        1. Query Triage & Vector RAG with Confidence Guardrail
        2. Tool 1: verify_user
        3. Tool 2: get_tier_policy
        4. Tool 3: execute_action (with deterministic policy boundary checks)
        5. Response Synthesis & Observability Trace emission
        """
        start_time = time.perf_counter()
        session = self.get_or_create_session(session_id, user_id)
        effective_user_id = session.user_id

        # Record User Message
        user_msg = ChatMessage(role="user", content=query)
        session.messages.append(user_msg)

        tool_calls: List[ToolCallRecord] = []
        tokens_in = len(query.split()) * 4 + 180  # approximate system prompt tokens
        tokens_out = 0

        # Initial Status
        yield {
            "event": "status",
            "data": {
                "step": "triage",
                "message": "Analyzing query and searching policy knowledge base...",
                "session_id": session.session_id
            }
        }

        # STEP 1: Vector RAG & Confidence Guardrail
        rag_start = time.perf_counter()
        retrieved_chunks, confidence, guardrail_triggered = rag_engine.retrieve(query)
        rag_duration = (time.perf_counter() - rag_start) * 1000

        if force_low_confidence:
            confidence = 0.22
            guardrail_triggered = True

        yield {
            "event": "status",
            "data": {
                "step": "rag_complete",
                "message": f"Retrieved {len(retrieved_chunks)} policy chunks. Grounding confidence: {int(confidence * 100)}%",
                "confidence_score": confidence,
                "chunks": retrieved_chunks
            }
        }

        # Check for conversational greetings
        greetings = ["hello", "hi", "hey", "good morning", "good afternoon", "howdy", "greetings"]
        clean_q = re.sub(r"[^\w\s]", "", query.lower()).strip()
        if clean_q in greetings:
            user_info = tool_service.verify_user(effective_user_id)
            user_name = user_info.get("name", "there")
            user_tier = user_info.get("tier", "Pro")
            welcome_text = (
                f"Hello {user_name}! 👋 I'm your Loopp Support AI Assistant, and I have your **{user_tier} Plan** verified.\n\n"
                f"How can I help you today? You can ask me to:\n"
                f"- **Process a refund or credit adjustment**\n"
                f"- **Review your tier SLA and support channels**\n"
                f"- **Resolve billing or invoice questions**"
            )
            yield {"event": "token", "data": {"content": welcome_text}}
            yield {"event": "done", "data": {"status": "completed", "session_id": session.session_id}}
            return

        # Check Confidence Guardrail
        if guardrail_triggered:
            ticket_id = f"TICK-CONF-{uuid.uuid4().hex[:5].upper()}"
            guardrail_reason = (
                f"Grounding confidence ({confidence:.2f}) dropped below policy threshold (0.45). "
                "Query is out-of-scope or unverified in documentation."
            )

            yield {
                "event": "guardrail",
                "data": {
                    "triggered": True,
                    "confidence": confidence,
                    "reason": guardrail_reason,
                    "action": "Routing to Human Escalation Tier to prevent hallucination"
                }
            }

            assistant_reply = (
                f"I want to make sure you get the exact right assistance, but your query falls outside our "
                f"automated self-service documentation (confidence score: {int(confidence*100)}%).\n\n"
                f"🛡️ **Guardrail Triggered:** To prevent incorrect guidance or hallucination, I have safely routed "
                f"this issue to our Human Support Specialist queue under **Ticket #{ticket_id}**.\n\n"
                f"A specialist will review your question and follow up directly via email."
            )

            total_latency = (time.perf_counter() - start_time) * 1000
            tokens_out = len(assistant_reply.split()) * 4
            total_tokens = tokens_in + tokens_out
            est_cost = (tokens_in * 0.00015 + tokens_out * 0.0006) / 1000

            trace = ObservabilityTrace(
                session_id=session.session_id,
                query=query,
                latency_ms=round(total_latency, 2),
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                total_tokens=total_tokens,
                estimated_cost_usd=round(est_cost, 6),
                model="agent-reasoning-engine-v1",
                tools_called=tool_calls,
                rag_retrieval_chunks=len(retrieved_chunks),
                confidence_score=confidence,
                guardrail_triggered=True,
                guardrail_reason=guardrail_reason,
                escalated_to_human=True,
                escalation_ticket_id=ticket_id
            )
            session.traces.append(trace)

            yield {
                "event": "token",
                "data": {"content": assistant_reply}
            }
            yield {
                "event": "trace",
                "data": trace.model_dump()
            }
            yield {
                "event": "done",
                "data": {"status": "completed", "escalated": True, "session_id": session.session_id}
            }
            return

        # STEP 2: TOOL 1 - verify_user
        t1_start = time.perf_counter()
        t1_record = ToolCallRecord(
            tool_name="verify_user",
            arguments={"user_id": effective_user_id}
        )
        yield {
            "event": "tool_start",
            "data": {
                "tool_name": "verify_user",
                "message": f"Verifying user identity and subscription status for '{effective_user_id}'...",
                "arguments": t1_record.arguments
            }
        }

        try:
            user_info = tool_service.verify_user(effective_user_id, simulate_failure=simulate_tool_failure)
            session.user_profile = user_info
            t1_record.status = "completed"
            t1_record.result = user_info
            t1_record.duration_ms = round((time.perf_counter() - t1_start) * 1000, 2)
            tool_calls.append(t1_record)

            yield {
                "event": "tool_end",
                "data": {
                    "tool_name": "verify_user",
                    "status": "completed",
                    "result": user_info,
                    "duration_ms": t1_record.duration_ms
                }
            }
        except Exception as e:
            t1_record.status = "failed"
            t1_record.error_message = str(e)
            t1_record.duration_ms = round((time.perf_counter() - t1_start) * 1000, 2)
            tool_calls.append(t1_record)

            yield {
                "event": "tool_end",
                "data": {
                    "tool_name": "verify_user",
                    "status": "failed",
                    "error": str(e),
                    "duration_ms": t1_record.duration_ms
                }
            }
            # Graceful error recovery state
            err_reply = (
                f"⚠️ **Graceful Recovery Mode Activated:** We encountered a temporary upstream timeout while connecting "
                f"to the user directory (`{str(e)}`). To protect your session, no automated changes were made. "
                f"Our incident monitor has logged this event."
            )
            yield {"event": "token", "data": {"content": err_reply}}
            yield {"event": "done", "data": {"status": "error_recovered", "session_id": session.session_id}}
            return

        user_tier = user_info.get("tier", "Starter")

        # STEP 3: TOOL 2 - get_tier_policy
        t2_start = time.perf_counter()
        t2_record = ToolCallRecord(
            tool_name="get_tier_policy",
            arguments={"tier": user_tier, "topic": "refund_and_sla"}
        )
        yield {
            "event": "tool_start",
            "data": {
                "tool_name": "get_tier_policy",
                "message": f"Fetching contract terms and refund SLA for '{user_tier}' tier...",
                "arguments": t2_record.arguments
            }
        }

        tier_policy = tool_service.get_tier_policy(user_tier, topic="refund_and_sla")
        t2_record.status = "completed"
        t2_record.result = tier_policy
        t2_record.duration_ms = round((time.perf_counter() - t2_start) * 1000, 2)
        tool_calls.append(t2_record)

        yield {
            "event": "tool_end",
            "data": {
                "tool_name": "get_tier_policy",
                "status": "completed",
                "result": tier_policy,
                "duration_ms": t2_record.duration_ms
            }
        }

        # STEP 4: TOOL 3 - execute_action (Mock Refund or Escalation)
        # Parse potential dollar amount from query
        amount_match = re.search(r"\$?(\d+(\.\d{1,2})?)", query)
        requested_amount = float(amount_match.group(1)) if amount_match else 40.0
        is_refund_query = any(k in query.lower() for k in ["refund", "credit", "chargeback", "cancel", "return", "bill"])

        action_type = "issue_refund" if is_refund_query else "update_account"
        
        t3_start = time.perf_counter()
        t3_record = ToolCallRecord(
            tool_name="execute_action",
            arguments={
                "action_type": action_type,
                "user_id": effective_user_id,
                "amount": requested_amount,
                "reason": f"Customer request: {query[:60]}"
            }
        )
        yield {
            "event": "tool_start",
            "data": {
                "tool_name": "execute_action",
                "message": f"Executing simulated action '{action_type}' (Requested: ${requested_amount:.2f}, Policy Cap: ${tier_policy['max_instant_refund']:.2f})...",
                "arguments": t3_record.arguments
            }
        }

        action_result = tool_service.execute_action(
            action_type=action_type,
            user_id=effective_user_id,
            amount=requested_amount,
            reason=f"Customer request: {query[:60]}"
        )
        t3_record.status = "completed"
        t3_record.result = action_result
        t3_record.duration_ms = round((time.perf_counter() - t3_start) * 1000, 2)
        tool_calls.append(t3_record)

        yield {
            "event": "tool_end",
            "data": {
                "tool_name": "execute_action",
                "status": "completed",
                "result": action_result,
                "duration_ms": t3_record.duration_ms
            }
        }

        # STEP 5: Response Synthesis
        yield {
            "event": "status",
            "data": {
                "step": "synthesis",
                "message": "Synthesizing verified response with audit references..."
            }
        }

        user_name = user_info.get("name", "Valued Customer")
        sla_hours = tier_policy.get("sla_response_hours", 4)
        max_instant = tier_policy.get("max_instant_refund", 50.0)

        if action_result.get("status") == "success":
            response_text = (
                f"Hello {user_name}! I have verified your account and processed your request under your **{user_tier} Plan**.\n\n"
                f"✅ **Simulated Refund Approved:**\n"
                f"- **Transaction ID:** `{action_result.get('transaction_id')}`\n"
                f"- **Amount:** ${requested_amount:.2f} (Within your {user_tier} policy cap of ${max_instant:.2f})\n"
                f"- **Policy Reference:** 30-day satisfaction guarantee ({tier_policy.get('policy_summary')})\n\n"
                f"The credit will reflect in your simulated billing statement immediately. Is there anything else I can help you with today?"
            )
            escalated = False
            ticket_id = None
        elif action_result.get("status") == "escalated_to_human":
            ticket_id = action_result.get("ticket_id")
            response_text = (
                f"Hello {user_name}! I verified your **{user_tier} Plan**, but noticed your requested amount of **${requested_amount:.2f}** "
                f"exceeds the automatic instant-approval limit of **${max_instant:.2f}** for your tier.\n\n"
                f"🛡️ **Deterministic Guardrail Enforced:**\n"
                f"- **Escalation Ticket:** `{ticket_id}`\n"
                f"- **Reason:** Amount exceeds Tier policy cap\n"
                f"- **Guaranteed SLA Response:** Within **{sla_hours} hours** from our Senior Finance Operations team.\n\n"
                f"Your ticket has been prioritized and routed to your dedicated account queue."
            )
            escalated = True
        else:
            response_text = (
                f"Hello {user_name}! I verified your **{user_tier} Plan**. {action_result.get('message')}\n\n"
                f"Your support SLA response window is **{sla_hours} hours**."
            )
            escalated = False
            ticket_id = None

        total_latency = (time.perf_counter() - start_time) * 1000
        tokens_out = len(response_text.split()) * 4
        total_tokens = tokens_in + tokens_out
        est_cost = (tokens_in * 0.00015 + tokens_out * 0.0006) / 1000

        trace = ObservabilityTrace(
            session_id=session.session_id,
            query=query,
            latency_ms=round(total_latency, 2),
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            total_tokens=total_tokens,
            estimated_cost_usd=round(est_cost, 6),
            model="agent-reasoning-engine-v1",
            tools_called=tool_calls,
            rag_retrieval_chunks=len(retrieved_chunks),
            confidence_score=confidence,
            guardrail_triggered=escalated,
            guardrail_reason="Refund amount exceeds tier policy cap" if escalated else None,
            escalated_to_human=escalated,
            escalation_ticket_id=ticket_id
        )
        session.traces.append(trace)

        # Stream response token by token or in blocks
        yield {
            "event": "token",
            "data": {"content": response_text}
        }

        # Emit the complete observability trace
        yield {
            "event": "trace",
            "data": trace.model_dump()
        }

        yield {
            "event": "done",
            "data": {
                "status": "completed",
                "session_id": session.session_id,
                "escalated": escalated,
                "latency_ms": trace.latency_ms
            }
        }

# Global orchestrator singleton
agent_orchestrator = AgentOrchestrator()
