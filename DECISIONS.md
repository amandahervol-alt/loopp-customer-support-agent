# Architectural Decision Records (ADRs)

Project: **Loopp Customer Support AI Agent**  
Author: **Amanda Hervol**  
Status: **Approved / Production-Ready**

---

## ADR 001: Deterministic State Machine vs. Unconstrained ReAct Loops

### Context
Autonomous LLM agents that operate on unconstrained ReAct (Reason + Act) loops frequently suffer from non-deterministic tool looping, state drift, and hallucinated function calls in high-stakes environments like customer billing and account tier changes.

### Decision
We implemented a **finite state machine with schema-constrained tool execution** in Python (FastAPI + Pydantic). 
1. The reasoning loop follows a strict pipeline: `TRIAGE / RAG` ➡️ `USER_VERIFICATION` ➡️ `POLICY_RETRIEVAL` ➡️ `ACTION_EXECUTION` ➡️ `SYNTHESIS`.
2. Each tool interface is governed by strongly typed Pydantic models.
3. The LLM cannot directly trigger financial transactions without passing through the deterministic `execute_action` boundary.

### Consequences
* **Positive:** Zero business-rule hallucinations; financial caps are enforced strictly by code, not prompt compliance; 100% auditability.
* **Negative:** Slightly less flexibility for completely unexpected edge cases, which are intentionally diverted to the Human Escalation tier.

---

## ADR 002: Dual-Tier Guardrails (Semantic Confidence + Rule Caps)

### Context
Customer support inquiries fall into three categories:
1. Valid inquiries within standard documentation.
2. High-value requests that exceed policy allowances (e.g., asking for a $500 refund on a $50-cap Starter plan).
3. Out-of-scope or adversarial queries (e.g., prompt injection, internal system prompts, unrelated advice).

### Decision
We deployed a **two-stage guardrail architecture**:
* **Stage 1 (Semantic Retrieval Guardrail):** Evaluates vector cosine similarity over support documentation. Queries with confidence $< 0.45$ or triggering out-of-scope classifiers are halted immediately and routed to human review with an auto-generated ticket.
* **Stage 2 (Deterministic Execution Guardrail):** Inside `execute_action`, refund amounts are compared against the user's tier maximum (`Starter: $50`, `Pro: $250`, `Enterprise: $1000`). If a user requests an amount above their tier cap, the tool intercepts the call and outputs a structured escalation ticket with guaranteed SLA response times.

### Consequences
* Eliminates accidental financial leakage.
* Protects the model from generating plausible-sounding but unauthorized promises to customers.

---

## ADR 003: Real-Time Observability & Telemetry Overhead

### Context
Production AI applications require real-time visibility into token usage, latency, and tool invocations, but logging must not degrade streaming response performance.

### Decision
We built an **in-memory Observability Tracer** attached directly to the Server-Sent Events (SSE) pipeline:
* Tool timings are tracked via high-resolution monotonic clocks (`time.perf_counter()`).
* Token counts are calculated per turn, and cost is estimated using standardized frontier pricing formulas.
* The complete `ObservabilityTrace` payload is dispatched via a dedicated `trace` SSE event, populated instantly into the UI's collapsible Observability Drawer without blocking the text stream.

---

## ADR 004: Dual-Mode Audio UX & Interruption Handling

### Context
Voice-enabled AI applications often suffer from awkward turn-taking, high audio latency, and lack of interruption capabilities.

### Decision
We designed a hybrid voice architecture:
* Utilizes high-performance client-side Web Audio API canvas rendering for dynamic real-time audio waveforms.
* Uses the Web Speech API with bidirectional interruption management: when the user clicks or speaks, active audio synthesis is canceled immediately (`speechSynthesis.cancel()`), switching instantly back to the listening state.

### Consequences
* Sub-100ms visual waveform feedback.
* Zero external audio streaming server dependencies, ensuring rapid deployment and reliability across modern browsers.
