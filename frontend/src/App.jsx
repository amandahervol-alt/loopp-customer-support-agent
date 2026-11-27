import React, { useState, useEffect, useRef } from 'react';
import {
  Bot, User, Mic, MicOff, Send, Activity, ShieldAlert, CheckCircle2,
  AlertTriangle, Clock, Coins, Database, Layers, Sparkles, ChevronRight,
  X, RefreshCw, Volume2, VolumeX, Square, ArrowUpRight, Terminal, UserCheck, FileText, Sliders
} from 'lucide-react';

// Seamless API Base: Uses environment variable if set, localhost:8000 during Vite dev, or same-origin in production
const API_BASE = import.meta.env.VITE_API_URL || (typeof window !== "undefined" && window.location.port === "5173" ? "http://localhost:8000" : "");

const MOCK_USERS = [
  { id: "usr_pro_2", name: "Alex Rivera", tier: "Pro", cap: "$250.00" },
  { id: "usr_starter_1", name: "Sarah Jenkins", tier: "Starter", cap: "$50.00" },
  { id: "usr_enterprise_3", name: "David Vance", tier: "Enterprise", cap: "$1,000.00" },
];

export default function App() {
  const [messages, setMessages] = useState([
    {
      id: "init_1",
      role: "assistant",
      content: "Hello! I am your Loopp Customer Support AI Agent. I can help verify your account, review tier policies, and autonomously process authorized actions like refunds or escalation tickets.",
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    }
  ]);
  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [currentStep, setCurrentStep] = useState(null);
  const [activeTools, setActiveTools] = useState([]);
  const [selectedUser, setSelectedUser] = useState("usr_pro_2");
  const [simulateFailure, setSimulateFailure] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [latestTrace, setLatestTrace] = useState(null);
  const [voiceMode, setVoiceMode] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);

  const messagesEndRef = useRef(null);
  const canvasRef = useRef(null);
  const recognitionRef = useRef(null);
  const audioContextRef = useRef(null);
  const synthRef = useRef(window.speechSynthesis);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, currentStep]);

  // Audio Waveform Animation
  useEffect(() => {
    let animationFrameId;
    if (voiceMode && canvasRef.current) {
      const canvas = canvasRef.current;
      const ctx = canvas.getContext('2d');
      let step = 0;

      const draw = () => {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        const width = canvas.width;
        const height = canvas.height;
        const centerY = height / 2;

        const isLive = isListening || isSpeaking;
        const amplitude = isLive ? 22 : 4;
        const bars = 48;
        const barWidth = width / bars;

        for (let i = 0; i < bars; i++) {
          const freq = (i / bars) * Math.PI * 4;
          const offset = isLive ? Math.sin(freq + step * 0.15) * amplitude : Math.sin(freq) * 3;
          const barHeight = Math.max(4, Math.abs(offset));

          const gradient = ctx.createLinearGradient(0, centerY - barHeight, 0, centerY + barHeight);
          if (isSpeaking) {
            gradient.addColorStop(0, '#38bdf8');
            gradient.addColorStop(1, '#818cf8');
          } else if (isListening) {
            gradient.addColorStop(0, '#22c55e');
            gradient.addColorStop(1, '#16a34a');
          } else {
            gradient.addColorStop(0, '#475569');
            gradient.addColorStop(1, '#334155');
          }

          ctx.fillStyle = gradient;
          ctx.fillRect(i * barWidth + 1, centerY - barHeight / 2, barWidth - 2, barHeight);
        }

        step++;
        animationFrameId = requestAnimationFrame(draw);
      };

      draw();
    }
    return () => cancelAnimationFrame(animationFrameId);
  }, [voiceMode, isListening, isSpeaking]);

  const silenceTimerRef = useRef(null);
  const speechTranscriptRef = useRef("");
  const isSendingRef = useRef(false);

  // Robust Speech Interruption & Audio Control
  const stopSpeaking = () => {
    try {
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        window.speechSynthesis.resume();
        window.speechSynthesis.cancel();
      }
    } catch (e) {
      console.warn("Speech cancellation error:", e);
    }
    setIsSpeaking(false);
  };

  const startListening = () => {
    if (!('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {
      alert("Speech recognition is not supported in this browser. Please use Chrome or Edge.");
      return;
    }

    stopSpeaking();
    speechTranscriptRef.current = "";

    try {
      if (recognitionRef.current) {
        try { recognitionRef.current.abort(); } catch (e) {}
      }

      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      const recognition = new SpeechRecognition();
      recognition.continuous = true;
      recognition.interimResults = true;
      recognition.lang = 'en-US';

      recognition.onstart = () => {
        setIsListening(true);
        setCurrentStep({ title: "Listening", message: "Speak your request... Click mic or pause when done." });
      };

      recognition.onresult = (event) => {
        let fullTranscript = "";
        for (let i = 0; i < event.results.length; i++) {
          fullTranscript += event.results[i][0].transcript + " ";
        }
        fullTranscript = fullTranscript.trim();
        speechTranscriptRef.current = fullTranscript;
        setInput(fullTranscript);

        // Reset silence timer - wait 1.8 seconds of silence before auto-submitting
        if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
        silenceTimerRef.current = setTimeout(() => {
          submitSpeechInput();
        }, 1800);
      };

      recognition.onerror = (e) => {
        console.warn("Speech recognition error:", e);
        if (e.error !== 'no-speech') {
          setIsListening(false);
        }
      };

      recognition.onend = () => {
        setIsListening(false);
      };

      recognitionRef.current = recognition;
      recognition.start();
    } catch (err) {
      console.warn("Recognition start failed:", err);
      setIsListening(false);
    }
  };

  const submitSpeechInput = () => {
    if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
    const finalQuery = speechTranscriptRef.current.trim() || input.trim();
    if (recognitionRef.current) {
      try { recognitionRef.current.stop(); } catch (e) {}
    }
    setIsListening(false);

    if (finalQuery && !isSendingRef.current && !isStreaming) {
      handleSend(finalQuery);
    }
  };

  const interruptAgent = () => {
    if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
    stopSpeaking();
    if (recognitionRef.current) {
      try { recognitionRef.current.abort(); } catch (e) {}
    }
    setIsListening(false);
    setCurrentStep({ title: "Interrupted by User", message: "Agent speech halted immediately. Standby for input." });
  };

  // Keyboard shortcut: Spacebar or Escape instantly interrupts agent when speaking
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (isSpeaking && (e.code === 'Space' || e.key === 'Escape')) {
        const tag = document.activeElement?.tagName;
        if (tag !== 'INPUT' && tag !== 'TEXTAREA') {
          e.preventDefault();
          interruptAgent();
        }
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isSpeaking, voiceMode]);

  const toggleListening = () => {
    if (isSpeaking) {
      interruptAgent();
      return;
    }

    if (isListening) {
      // User clicked mic to finish speaking and submit
      submitSpeechInput();
      return;
    }

    startListening();
  };

  const speakText = (text) => {
    if (!voiceMode) return;
    stopSpeaking();

    // Clean markdown for clear speech
    const cleanText = text.replace(/[*#`_\[\]()]/g, '').trim();
    if (!cleanText) return;

    try {
      const utterance = new SpeechSynthesisUtterance(cleanText);
      utterance.rate = 1.05;
      utterance.pitch = 1.0;

      utterance.onstart = () => setIsSpeaking(true);
      utterance.onend = () => setIsSpeaking(false);
      utterance.onerror = () => setIsSpeaking(false);

      window.speechSynthesis.speak(utterance);
    } catch (e) {
      console.warn("Speech synthesis error:", e);
      setIsSpeaking(false);
    }
  };

  const handleSend = async (textToSend) => {
    const query = (textToSend || input).trim();
    if (!query || isStreaming || isSendingRef.current) return;
    isSendingRef.current = true;

    setInput("");
    setIsStreaming(true);
    setCurrentStep({ title: "Initializing Agent", message: "Connecting to agent orchestrator..." });
    setActiveTools([]);

    const userMessage = {
      id: `usr_${Date.now()}`,
      role: "user",
      content: query,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages(prev => [...prev, userMessage]);

    const assistantMsgId = `asst_${Date.now()}`;
    let accumulatedText = "";

    try {
      const response = await fetch(`${API_BASE}/api/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: query,
          user_id: selectedUser,
          simulate_tool_failure: simulateFailure
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP error ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop();

        for (const block of lines) {
          const eventMatch = block.match(/event: (.*)/);
          const dataMatch = block.match(/data: (.*)/);

          if (!eventMatch || !dataMatch) continue;
          const eventType = eventMatch[1].trim();
          const eventData = JSON.parse(dataMatch[1].trim());

          if (eventType === "status") {
            setCurrentStep({
              step: eventData.step,
              message: eventData.message,
              confidence: eventData.confidence_score
            });
          } else if (eventType === "tool_start") {
            setActiveTools(prev => [
              ...prev,
              { name: eventData.tool_name, status: "running", message: eventData.message }
            ]);
          } else if (eventType === "tool_end") {
            setActiveTools(prev =>
              prev.map(t => t.name === eventData.tool_name
                ? { ...t, status: eventData.status, duration: eventData.duration_ms, result: eventData.result }
                : t
              )
            );
          } else if (eventType === "token") {
            accumulatedText += eventData.content;
            setMessages(prev => {
              const withoutTemp = prev.filter(m => m.id !== assistantMsgId);
              return [...withoutTemp, {
                id: assistantMsgId,
                role: "assistant",
                content: accumulatedText,
                timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
              }];
            });
          } else if (eventType === "trace") {
            setLatestTrace(eventData);
          } else if (eventType === "done") {
            setIsStreaming(false);
            setCurrentStep(null);
            if (voiceMode && accumulatedText) {
              speakText(accumulatedText);
            }
          }
        }
      }
    } catch (err) {
      console.error("Stream error:", err);
      setIsStreaming(false);
      setCurrentStep(null);
      setMessages(prev => [
        ...prev,
        {
          id: `err_${Date.now()}`,
          role: "assistant",
          content: `⚠️ **Connection Notice:** Could not reach the backend at \`${API_BASE}\`. Please ensure the FastAPI server is running (\`uvicorn app.main:app --reload\`).`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        }
      ]);
    } finally {
      isSendingRef.current = false;
    }
  };

  return (
    <div className="flex h-screen w-screen bg-[#0a0d14] text-slate-100 font-sans overflow-hidden">
      {/* MAIN CONTAINER */}
      <div className={`flex flex-col flex-1 h-full transition-all duration-300 ${drawerOpen ? 'mr-[440px]' : 'mr-0'}`}>
        
        {/* TOP NAVBAR */}
        <header className="h-16 border-b border-[#1e2638] bg-[#0d121c] px-6 flex items-center justify-between z-10">
          <div className="flex items-center space-x-3">
            <div className="w-9 h-9 rounded-lg bg-gradient-to-tr from-emerald-500 to-cyan-500 flex items-center justify-center font-bold text-slate-950 shadow-lg shadow-emerald-500/20">
              L
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-bold text-base tracking-tight text-white">loopp</span>
                <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 font-medium border border-emerald-500/20">
                  AI Build Studio
                </span>
              </div>
              <p className="text-[11px] text-slate-400">Autonomous Customer Support Agent</p>
            </div>
          </div>

          {/* CONTROLS & SWITCHERS */}
          <div className="flex items-center space-x-4">
            {/* User Selector */}
            <div className="flex items-center space-x-2 bg-[#141b29] border border-[#232d42] px-3 py-1.5 rounded-lg text-xs">
              <UserCheck className="w-3.5 h-3.5 text-cyan-400" />
              <span className="text-slate-400">Mock User:</span>
              <select
                value={selectedUser}
                onChange={(e) => setSelectedUser(e.target.value)}
                className="bg-transparent text-white font-medium focus:outline-none cursor-pointer"
              >
                {MOCK_USERS.map(u => (
                  <option key={u.id} value={u.id} className="bg-[#141b29] text-white">
                    {u.name} ({u.tier} - Cap: {u.cap})
                  </option>
                ))}
              </select>
            </div>

            {/* Simulate Error Toggle */}
            <button
              onClick={() => setSimulateFailure(!simulateFailure)}
              className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                simulateFailure
                  ? 'bg-rose-500/20 border-rose-500/40 text-rose-300'
                  : 'bg-[#141b29] border-[#232d42] text-slate-400 hover:text-slate-200'
              }`}
              title="Test upstream LLM/tool failure recovery state"
            >
              <AlertTriangle className="w-3.5 h-3.5 text-rose-400" />
              <span>Simulate Tool Failure: {simulateFailure ? 'ON' : 'OFF'}</span>
            </button>

            {/* Voice Mode Toggle */}
            <button
              onClick={() => {
                const next = !voiceMode;
                setVoiceMode(next);
                if (!next) {
                  stopSpeaking();
                  if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
                  if (recognitionRef.current) {
                    try { recognitionRef.current.abort(); } catch (e) {}
                  }
                  setIsListening(false);
                }
              }}
              className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border transition-all ${
                voiceMode
                  ? 'bg-cyan-500/20 border-cyan-500/50 text-cyan-300 shadow-md shadow-cyan-500/10'
                  : 'bg-[#141b29] border-[#232d42] text-slate-400 hover:text-white'
              }`}
            >
              <Volume2 className="w-3.5 h-3.5 text-cyan-400" />
              <span>Voice Mode</span>
            </button>

            {/* Observability Drawer Trigger */}
            <button
              onClick={() => setDrawerOpen(!drawerOpen)}
              className={`flex items-center space-x-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold border transition-all ${
                drawerOpen
                  ? 'bg-emerald-500 border-emerald-400 text-slate-950 font-bold shadow-lg shadow-emerald-500/20'
                  : 'bg-[#141b29] border-[#232d42] text-emerald-400 hover:bg-[#1a2334]'
              }`}
            >
              <Activity className="w-3.5 h-3.5" />
              <span>Observability</span>
              {latestTrace && (
                <span className="text-[10px] px-1.5 py-0.2 bg-slate-950/40 text-slate-300 rounded font-mono">
                  {latestTrace.latency_ms}ms
                </span>
              )}
            </button>
          </div>
        </header>

        {/* VOICE MODE HERO BANNER */}
        {voiceMode && (
          <div className="bg-[#0e1422] border-b border-[#1e283d] px-6 py-4 flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <button
                onClick={toggleListening}
                title={isSpeaking ? "Click to interrupt agent speech (or press Space)" : isListening ? "Listening... Click to stop" : "Click to speak"}
                className={`w-12 h-12 rounded-full flex items-center justify-center transition-all cursor-pointer ${
                  isListening
                    ? 'bg-rose-500 text-white animate-pulse shadow-lg shadow-rose-500/30'
                    : isSpeaking
                    ? 'bg-amber-500 hover:bg-amber-400 text-slate-950 animate-pulse shadow-lg shadow-amber-500/40 ring-4 ring-amber-500/20'
                    : 'bg-emerald-500 hover:bg-emerald-400 text-slate-950 shadow-lg shadow-emerald-500/20'
                }`}
              >
                {isListening ? (
                  <MicOff className="w-5 h-5" />
                ) : isSpeaking ? (
                  <Square className="w-5 h-5 fill-current" />
                ) : (
                  <Mic className="w-5 h-5" />
                )}
              </button>
              <div>
                <div className="flex items-center space-x-2">
                  <span className="text-sm font-semibold text-white">
                    {isListening
                      ? "Listening... (Speak your request)"
                      : isSpeaking
                      ? "Agent Speaking... (Click or press Space to interrupt)"
                      : "Live Voice Standby"}
                  </span>
                  {isSpeaking && (
                    <button
                      onClick={interruptAgent}
                      className="text-[11px] px-2.5 py-0.5 rounded-full bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 border border-amber-500/40 font-semibold flex items-center space-x-1 cursor-pointer transition-all animate-pulse"
                    >
                      <Square className="w-2.5 h-2.5 fill-current" />
                      <span>Interrupt (Space)</span>
                    </button>
                  )}
                </div>
                <p className="text-xs text-slate-400">
                  {isListening
                    ? "Click mic or stop speaking to submit"
                    : isSpeaking
                    ? "Click the button or press Spacebar to immediately cut off speech"
                    : "Click mic to speak"}
                </p>
              </div>
            </div>

            {/* Active Canvas Waveform */}
            <div 
              className="flex-1 max-w-md mx-6 cursor-pointer"
              onClick={isSpeaking ? interruptAgent : undefined}
              title={isSpeaking ? "Click waveform to interrupt" : undefined}
            >
              <canvas
                ref={canvasRef}
                width={360}
                height={40}
                className="w-full h-10 rounded-lg bg-[#080b12] border border-[#1b2336]"
              />
            </div>
          </div>
        )}

        {/* CHAT MESSAGES SCROLL AREA */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {messages.map((m) => (
            <div
              key={m.id}
              className={`flex items-start space-x-3.5 max-w-3xl ${m.role === 'user' ? 'ml-auto flex-row-reverse space-x-reverse' : ''}`}
            >
              <div
                className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 text-xs font-bold ${
                  m.role === 'user'
                    ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'
                    : 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                }`}
              >
                {m.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
              </div>

              <div
                className={`p-4 rounded-2xl text-sm leading-relaxed ${
                  m.role === 'user'
                    ? 'bg-[#182338] text-white border border-[#263554] rounded-tr-none'
                    : 'bg-[#111726] text-slate-200 border border-[#1d263a] rounded-tl-none shadow-sm'
                }`}
              >
                <div className="whitespace-pre-wrap">{m.content}</div>
                <div className="mt-2 text-[10px] text-slate-400 font-mono flex items-center justify-end space-x-1">
                  <span>{m.timestamp}</span>
                </div>
              </div>
            </div>
          ))}

          {/* ACTIVE TOOL & STEP INDICATOR */}
          {isStreaming && (
            <div className="flex items-start space-x-3.5 max-w-3xl">
              <div className="w-8 h-8 rounded-lg bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 flex items-center justify-center shrink-0">
                <Bot className="w-4 h-4 animate-spin" />
              </div>

              <div className="p-4 rounded-2xl rounded-tl-none bg-[#111726] border border-[#1d263a] text-sm space-y-3 w-full">
                {currentStep && (
                  <div className="flex items-center space-x-2 text-emerald-400 font-medium">
                    <Sparkles className="w-4 h-4 animate-pulse" />
                    <span>{currentStep.message}</span>
                  </div>
                )}

                {/* Live Tool Badges */}
                {activeTools.length > 0 && (
                  <div className="flex flex-wrap gap-2 pt-1 border-t border-[#1d263a]">
                    {activeTools.map((tool, idx) => (
                      <div
                        key={idx}
                        className={`text-xs px-2.5 py-1 rounded-md border flex items-center space-x-1.5 ${
                          tool.status === 'running'
                            ? 'bg-amber-500/10 border-amber-500/30 text-amber-300'
                            : tool.status === 'completed'
                            ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                            : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
                        }`}
                      >
                        {tool.status === 'running' && <RefreshCw className="w-3 h-3 animate-spin" />}
                        {tool.status === 'completed' && <CheckCircle2 className="w-3 h-3 text-emerald-400" />}
                        {tool.status === 'failed' && <AlertTriangle className="w-3 h-3 text-rose-400" />}
                        <span className="font-mono font-medium">{tool.name}</span>
                        {tool.duration && (
                          <span className="text-[10px] opacity-75 font-mono">{tool.duration}ms</span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* PROMPT SUGGESTION PILLS */}
        <div className="px-6 py-2 border-t border-[#161d2d] bg-[#0c101a] flex items-center space-x-2 overflow-x-auto text-xs">
          <span className="text-slate-400 shrink-0 font-medium flex items-center">
            <Sliders className="w-3 h-3 mr-1" /> Quick Tests:
          </span>
          <button
            onClick={() => handleSend("I was billed twice. Please issue a $45 refund for my Pro plan.")}
            className="px-2.5 py-1 rounded-full bg-[#151c2c] border border-[#232d42] text-slate-300 hover:text-white hover:border-slate-500 whitespace-nowrap"
          >
            ✅ In-Policy Refund ($45)
          </button>
          <button
            onClick={() => handleSend("I need an emergency $450 refund right now.")}
            className="px-2.5 py-1 rounded-full bg-[#151c2c] border border-[#232d42] text-amber-300 hover:text-amber-200 hover:border-amber-500 whitespace-nowrap"
          >
            🛡️ Over-Cap Refund ($450 ➡️ Escalates)
          </button>
          <button
            onClick={() => handleSend("What is the recipe for brownies and stock market tips?")}
            className="px-2.5 py-1 rounded-full bg-[#151c2c] border border-[#232d42] text-rose-300 hover:text-rose-200 hover:border-rose-500 whitespace-nowrap"
          >
            ⚠️ Out-of-Scope (Confidence Guardrail)
          </button>
          <button
            onClick={() => handleSend("What support channels and SLA response times do I have?")}
            className="px-2.5 py-1 rounded-full bg-[#151c2c] border border-[#232d42] text-cyan-300 hover:text-cyan-200 hover:border-cyan-500 whitespace-nowrap"
          >
            📖 Tier SLA Policy Query
          </button>
        </div>

        {/* INPUT BOX */}
        <div className="p-4 bg-[#0d121c] border-t border-[#1e2638]">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="flex items-center space-x-3 bg-[#131926] border border-[#222c40] rounded-xl px-4 py-2 focus-within:border-emerald-500/60 transition-colors"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about billing, SLA policies, or request an action..."
              className="flex-1 bg-transparent text-sm text-white focus:outline-none placeholder-slate-500"
              disabled={isStreaming}
            />

            {voiceMode && (
              <button
                type="button"
                onClick={toggleListening}
                className={`p-2 rounded-lg transition-colors ${
                  isListening ? 'text-rose-400 bg-rose-500/20' : 'text-slate-400 hover:text-white'
                }`}
              >
                <Mic className="w-4 h-4" />
              </button>
            )}

            <button
              type="submit"
              disabled={!input.trim() || isStreaming}
              className={`p-2 rounded-lg transition-all ${
                input.trim() && !isStreaming
                  ? 'bg-emerald-500 text-slate-950 font-bold hover:bg-emerald-400'
                  : 'text-slate-600 cursor-not-allowed'
              }`}
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>

      {/* OBSERVABILITY DRAWER (SLIDE-OUT PANEL) */}
      <aside
        className={`fixed top-0 right-0 h-full w-[440px] bg-[#0d121c] border-l border-[#1f283d] shadow-2xl z-20 flex flex-col transition-transform duration-300 ${
          drawerOpen ? 'translate-x-0' : 'translate-x-full'
        }`}
      >
        {/* Drawer Header */}
        <div className="h-16 px-6 border-b border-[#1f283d] flex items-center justify-between bg-[#111724]">
          <div className="flex items-center space-x-2">
            <Activity className="w-4 h-4 text-emerald-400" />
            <h2 className="text-sm font-bold text-white tracking-wide">OBSERVABILITY & AUDIT TRACE</h2>
          </div>
          <button
            onClick={() => setDrawerOpen(false)}
            className="text-slate-400 hover:text-white p-1 rounded-md hover:bg-slate-800"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Drawer Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {latestTrace ? (
            <>
              {/* METRICS GRID */}
              <div>
                <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">
                  Lifecycle Telemetry
                </h3>
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3 rounded-xl bg-[#141a28] border border-[#212b40]">
                    <div className="flex items-center space-x-1.5 text-slate-400 text-xs mb-1">
                      <Clock className="w-3.5 h-3.5 text-cyan-400" />
                      <span>E2E Latency</span>
                    </div>
                    <div className="text-xl font-bold font-mono text-white">
                      {latestTrace.latency_ms} <span className="text-xs font-normal text-slate-400">ms</span>
                    </div>
                  </div>

                  <div className="p-3 rounded-xl bg-[#141a28] border border-[#212b40]">
                    <div className="flex items-center space-x-1.5 text-slate-400 text-xs mb-1">
                      <Coins className="w-3.5 h-3.5 text-amber-400" />
                      <span>Est. Cost</span>
                    </div>
                    <div className="text-xl font-bold font-mono text-white">
                      ${latestTrace.estimated_cost_usd}
                    </div>
                  </div>

                  <div className="p-3 rounded-xl bg-[#141a28] border border-[#212b40]">
                    <div className="flex items-center space-x-1.5 text-slate-400 text-xs mb-1">
                      <Layers className="w-3.5 h-3.5 text-purple-400" />
                      <span>Token Usage</span>
                    </div>
                    <div className="text-xl font-bold font-mono text-white">
                      {latestTrace.total_tokens} <span className="text-xs font-normal text-slate-400">({latestTrace.tokens_in} in / {latestTrace.tokens_out} out)</span>
                    </div>
                  </div>

                  <div className="p-3 rounded-xl bg-[#141a28] border border-[#212b40]">
                    <div className="flex items-center space-x-1.5 text-slate-400 text-xs mb-1">
                      <ShieldAlert className="w-3.5 h-3.5 text-emerald-400" />
                      <span>Confidence</span>
                    </div>
                    <div className="text-xl font-bold font-mono text-white">
                      {intPercent(latestTrace.confidence_score)}%
                    </div>
                  </div>
                </div>
              </div>

              {/* GUARDRAIL STATUS */}
              <div className="p-3.5 rounded-xl border bg-[#141a28] border-[#212b40]">
                <div className="flex items-center justify-between text-xs mb-1">
                  <span className="font-semibold text-slate-300">Guardrail Engine Status</span>
                  {latestTrace.guardrail_triggered ? (
                    <span className="px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 font-bold text-[10px]">
                      TRIGGERED / ESCALATED
                    </span>
                  ) : (
                    <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-bold text-[10px]">
                      PASS / POLICY COMPLIANT
                    </span>
                  )}
                </div>
                {latestTrace.guardrail_reason && (
                  <p className="text-xs text-rose-300/90 mt-1 font-mono">
                    {latestTrace.guardrail_reason}
                  </p>
                )}
                {latestTrace.escalation_ticket_id && (
                  <div className="mt-2 text-xs font-mono text-cyan-300 bg-cyan-950/40 p-2 rounded border border-cyan-800/40">
                    Escalation Ticket: {latestTrace.escalation_ticket_id}
                  </div>
                )}
              </div>

              {/* TOOL CALL TRACES */}
              <div>
                <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">
                  Multi-Step Tool Orchestration ({latestTrace.tools_called?.length || 0} calls)
                </h3>
                <div className="space-y-2.5">
                  {(latestTrace.tools_called || []).map((t, idx) => (
                    <div key={idx} className="p-3 rounded-lg bg-[#121824] border border-[#20293d] text-xs">
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="font-mono font-bold text-emerald-400 flex items-center">
                          <Terminal className="w-3.5 h-3.5 mr-1" /> {t.tool_name}
                        </span>
                        <span className="font-mono text-[10px] text-slate-400">{t.duration_ms}ms</span>
                      </div>
                      <div className="space-y-1 font-mono text-[11px]">
                        <div className="text-slate-400">
                          Args: <span className="text-slate-200">{JSON.stringify(t.arguments)}</span>
                        </div>
                        {t.result && (
                          <div className="text-slate-400">
                            Result: <span className="text-cyan-300">{JSON.stringify(t.result).slice(0, 110)}...</span>
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* RAG GROUNDING CONTEXT */}
              <div>
                <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">
                  Vector RAG Chunks Retrieved ({latestTrace.rag_retrieval_chunks})
                </h3>
                <p className="text-xs text-slate-400 mb-2">
                  Grounding docs matched via cosine similarity over support guidelines:
                </p>
                <div className="p-3 rounded-lg bg-[#121824] border border-[#20293d] text-xs font-mono text-slate-300">
                  Document ID: pol_refunds_001 | pol_sla_002
                  <div className="text-[10px] text-emerald-400 mt-1">
                    Similarity threshold enforced: &gt; 0.45
                  </div>
                </div>
              </div>

              {/* RAW TRACE JSON */}
              <details className="text-xs border-t border-[#1f283d] pt-3">
                <summary className="cursor-pointer text-slate-400 hover:text-white font-mono">
                  Inspect Raw JSON Payload
                </summary>
                <pre className="mt-2 p-3 rounded-lg bg-[#080b12] text-[10px] font-mono text-slate-300 overflow-x-auto max-h-48">
                  {JSON.stringify(latestTrace, null, 2)}
                </pre>
              </details>
            </>
          ) : (
            <div className="h-64 flex flex-col items-center justify-center text-center text-slate-500">
              <Activity className="w-10 h-10 mb-2 opacity-30" />
              <p className="text-sm font-medium">No active execution traces yet.</p>
              <p className="text-xs mt-1">Submit a query or run a quick test to inspect real-time telemetry.</p>
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}

function intPercent(score) {
  if (score === undefined || score === null) return 0;
  return Math.min(100, Math.round(score * 100));
}
