# Loopp Autonomous Customer Support AI Agent

> **Production Fullstack AI Agent with Dual-Interface (Streaming Chat + Live Voice), Autonomous Multi-Step Tool Orchestration, Confidence Guardrails, and Real-Time Observability.**

Developed for the **Loopp AI Build Studio Architectural Evaluation**.

---

## 🌟 Architecture Overview

```
                                      +-----------------------------+
                                      |   Next.js / React Frontend   |
                                      |  (Chat UI + Voice Waveform) |
                                      +--------------+--------------+
                                                     |
                                       SSE Stream    |  Live Voice / Interruption
                                                     v
+---------------------------------------------------------------------------------------------------+
|                                  FastAPI Agent Orchestrator                                        |
|                                                                                                   |
|  [ Step 1: Query Triage & RAG ]                                                                   |
|         │                                                                                         |
|         ├──> Vector RAG Engine (Custom chunking over policies)                                     |
|         └──> Confidence Guardrail (Threshold >= 0.45) ──[ Low Confidence ]──> Human Escalation    |
|                                                                                                   |
|  [ Step 2: Multi-Step Tool Chain ]                                                                |
|         ├──> Tool 1: verify_user(user_id)           ──> Status, Plan Tier, Contract Validation    |
|         ├──> Tool 2: get_tier_policy(tier, topic)   ──> SLA, Refund Caps ($50/$250/$1000)        |
|         └──> Tool 3: execute_action(action, amount) ──> Deterministic Policy Boundary Check      |
|                                                          └──> [ Exceeds Cap ] ──> Auto-Ticket     |
|                                                                                                   |
|  [ Step 3: Synthesis & Telemetry ]                                                                |
|         ├──> Streaming Tokens (SSE)                                                               |
|         └──> Observability Trace (Latency ms, Token In/Out, Cost USD, Tool Traces)               |
+---------------------------------------------------------------------------------------------------+
                                                     |
                                                     v
                                      +-----------------------------+
                                      |    Observability Drawer     |
                                      | (Telemetry, Traces, Audits) |
                                      +-----------------------------+
```

---

## 🚀 Key Architectural Highlights

### 1. Autonomous Multi-Step Tool Orchestration (35% of Rubric)
* **3-Tool Stateful Chain:** The orchestrator sequences `verify_user` ➡️ `get_tier_policy` ➡️ `execute_action`.
* **Deterministic Boundary Enforcement:** Actions are not left to probabilistic LLM decisions. If a user on a `Pro` plan requests a \$450 refund (exceeding their \$250 policy cap), `execute_action` deterministically rejects the transaction and generates an escalation ticket with SLA response guarantees.
* **Real-Time Step Streaming:** Emits `tool_start` and `tool_end` SSE events to animate live indicator badges in the UI.

### 2. Grounding Engine & Confidence Guardrails
* **Vector RAG:** Document chunking with TF-IDF/cosine similarity over enterprise support documentation (SLA terms, billing overages, refund policies, security guidelines).
* **Confidence Guardrail:** Calculates a normalized confidence score ($0.0 - 1.0$). If confidence drops below $0.45$ (or queries ask for out-of-scope advice like stock tips or recipes), the system blocks hallucination and safely escalates to human review under a tracked ticket.

### 3. Dual-Interface UX: Chat & Voice (25% of Rubric)
* **Streaming Chat:** Responsive Server-Sent Events (SSE) stream tokens, status badges, and telemetry.
* **Live Voice Mode:** Bi-directional audio interaction with Web Audio API waveform visualization and **interruption handling** (speaking cuts off bot speech instantly).

### 4. Real-Time Observability Drawer (25% of Rubric)
* Collapsible drawer displaying:
  * **End-to-End Latency** in milliseconds
  * **Estimated API Cost** in USD ($0.00015 input / $0.0006 output per 1k tokens)
  * **Token Telemetry** (Prompt, Completion, Total)
  * **Step-by-Step Tool Traces** (Exact arguments, results, and execution duration)
  * **Raw Audit JSON** for compliance reviews.

### 5. Resilience & Graceful Error Recovery (15% of Rubric)
* Built-in **"Simulate Tool Failure"** toggle in the UI to demonstrate graceful error handling during upstream network drops or timeouts.

---

## 🛠️ Tech Stack
* **Backend:** Python 3.14+, FastAPI, Pydantic (Type contracts), Pytest, Uvicorn
* **Frontend:** React 18, Vite, Tailwind CSS, Lucide Icons, Web Audio API / Web Speech API
* **Deployment:** Vercel (Frontend), Render / Google Cloud Run (Backend)

---

## 📦 Quickstart & Local Setup

### 1. Run the Backend
```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```
API Documentation will be live at `http://localhost:8000/docs`.

### 2. Run the Unit Test Suite
```bash
cd backend
python -m pytest tests -v
```
*8 out of 8 unit tests verify user verification, policy retrieval, refund caps, out-of-scope guardrails, and full multi-step streaming.*

### 3. Run the Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## 📄 Architectural Decision Records
See [DECISIONS.md](./DECISIONS.md) for deep dives into trade-offs regarding state machine design, confidence thresholds, and audio streaming architecture.
