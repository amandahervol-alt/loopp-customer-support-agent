# Loom Video Walkthrough Script (3–4 Minutes)

**Role:** AI Engineer Architectural Take-Home  
**Company:** Loopp (AI Build Studio)  
**Presenter:** Amanda Hervol  
**Target Duration:** 3 minutes 30 seconds

---

## 🎬 Video Recording Checklist Before Hitting Record:
- [ ] Backend running (`uvicorn app.main:app --reload --port 8000`)
- [ ] Frontend open in browser (`http://localhost:5173`)
- [ ] Browser zoom at 100% or 110% for crisp readability
- [ ] Observability Drawer closed initially so you can pop it open during the demo
- [ ] Microphone tested and ready

---

## ⏱️ Scene-by-Scene Script

### 0:00 – 0:40 | Introduction & Architectural High Ground
**Screen:** Face camera in corner + Full browser view of Loopp AI Agent app.

> *"Hi Loopp team, I'm Amanda Hervol. Today I'm walking you through my submission for the AI Engineer practical assessment: a production-grade, stateful Customer Support Agent built with a FastAPI backend and a Next.js/React frontend.*  
>  
> *Rather than treating this as a basic chatbot, I architected this system around three core engineering pillars:*  
> *First, an autonomous multi-step reasoning loop with deterministic policy controls;*  
> *Second, a dual-interface UX supporting real-time streaming and live voice with interruption handling;*  
> *And third, zero-overhead observability with full lifecycle telemetry and confidence guardrails."*

---

### 0:40 – 1:35 | Multi-Step Tool Orchestration & In-Policy Refund
**Action:** Click the quick test pill: `✅ In-Policy Refund ($45)` or type `"I was billed twice. Please issue a $45 refund for my Pro plan."`

> *"Let's test an active scenario. Here, Alex Rivera is on our Pro plan with a $250 instant refund cap. When I submit this request, watch the live tool indicators:*  
>  
> *1. First, `verify_user` executes to confirm his identity and active contract.*  
> *2. Next, `get_tier_policy` retrieves his specific tier terms, SLA response time, and $250 cap.*  
> *3. Finally, `execute_action` safely processes the simulated $45 refund and generates a unique transaction ID.*  
>  
> *Notice how every single step streams status badges to the UI in real-time, keeping the user informed at every phase of the reasoning loop."*

---

### 1:35 – 2:15 | The Observability Drawer (Telemetry & Traces)
**Action:** Click the green **Observability** button in the top right to slide open the drawer.

> *"Now let's open the Observability Drawer. This is where engineering and operations teams get complete visibility into the system:*  
>  
> *- We see end-to-end latency down to the millisecond.*  
> *- Prompt and completion token counts with real-time cost estimation in USD.*  
> *- The exact 92% grounding confidence score.*  
> *- And a complete audit trail of each tool invocation with arguments, execution duration, and structured outputs.*  
>  
> *We can even expand the raw JSON payload for full SOC2 and enterprise audit compliance."*

---

### 2:15 – 2:50 | Deterministic Guardrails & Human Escalation
**Action:** Click the quick test pill: `🛡️ Over-Cap Refund ($450 ➡️ Escalates)`

> *"Now, let's examine our guardrails. What happens if a customer asks for a refund that exceeds their tier policy?*  
>  
> *Here, the customer requests $450—well above the Pro tier's $250 limit. Rather than relying on fuzzy prompt instructions, we enforce a deterministic code-level boundary:*  
> *The tool intercepts the request, blocks unauthorized disbursement, and automatically provisions an escalation ticket with a guaranteed 4-hour SLA response window from our Senior Finance team.*  
>  
> *Similarly, if someone asks an out-of-scope question like crypto trading advice, our vector RAG confidence guardrail drops below the 0.45 threshold and diverts to a human agent, preventing any hallucinations."*

---

### 2:50 – 3:30 | Dual-Interface Voice Mode & Interruption Handling
**Action:** Click **Voice Mode** in the navbar. Click the mic icon, speak a quick sentence, then interrupt the agent or show the audio waveform.

> *"Next, let's switch over to Live Voice Mode. Notice the real-time audio waveform powered by the Web Audio API.*  
>  
> *When I speak, the system captures speech seamlessly. And crucially, we have built-in interruption handling—if the agent is speaking and the customer speaks over it, the speech synthesis cancels immediately, mirroring human conversational turn-taking."*

---

### 3:30 – 3:50 | Code Quality, DECISIONS.md & Wrap-up
**Action:** Quickly show the GitHub repository tab or VS Code showing `README.md` and `DECISIONS.md`.

> *"In the repository, you'll find clean modular separation between the frontend, agent orchestrator, tools, and vector engine, backed by automated Pytest suites.*  
>  
> *I also included a DECISIONS.md file documenting our key architectural trade-offs around finite state machines, confidence thresholds, and audio streaming.*  
>  
> *Thank you for reviewing, and I look forward to discussing this build with the Loopp team!"*
