import React, { useRef, useState } from "react";
import { Hand, PhoneCall, PhoneOff, Radio, Send, ShieldAlert, Unlock } from "lucide-react";

interface LineEntry {
  who: "VEX" | "HANDLER" | "PROTOCOL";
  text: string;
}

const KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "0", "#"];

export default function App() {
  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [speakAloud, setSpeakAloud] = useState(true);
  const [input, setInput] = useState("Vex, check the guard badge for the blast door code!");
  const [session, setSession] = useState<any>(null);
  const [lines, setLines] = useState<LineEntry[]>([]);
  const streamBufRef = useRef("");

  const speak = (text: string) => {
    if (!speakAloud || typeof window === "undefined" || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.rate = 1.08;
    window.speechSynthesis.speak(u);
  };

  const connectCall = () => {
    const proto = window.location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${proto}://${window.location.host}/ws/conversation-relay`);
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      setLines([
        { who: "PROTOCOL", text: "Twilio ConversationRelay WebSocket connected -> sending {type:'setup'}" },
        {
          who: "VEX",
          text: "Handler, thank goodness you picked up! This is Vex inside Vault B2—the lights died and the blast door locked behind me. Ask me about the badge code or hit star to jam the cameras!",
        },
      ]);
      ws.send(JSON.stringify({ type: "setup", callSid: `CA-${Date.now()}` }));
      speak("Handler, thank goodness you picked up! This is Vex inside Vault B2, the lights died and the blast door locked behind me.");
    };

    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.type === "text") {
        streamBufRef.current += msg.token;
        if (msg.last) {
          const full = streamBufRef.current.trim();
          streamBufRef.current = "";
          setLines((prev) => [...prev, { who: "VEX", text: full }]);
          speak(full);
        }
      } else if (msg.type === "state") {
        setSession(msg.session);
      } else if (msg.type === "interrupt_ack") {
        setSession(msg.session);
        setLines((prev) => [
          ...prev,
          { who: "PROTOCOL", text: `BARGE-IN INTERRUPT HANDLED (#${msg.interruptions_handled}) — active TTS stream cancelled immediately.` },
        ]);
      }
    };

    ws.onclose = () => {
      setConnected(false);
    };
  };

  const hangup = () => {
    wsRef.current?.close();
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    setConnected(false);
  };

  const sendVoicePrompt = (override?: string) => {
    const text = (override ?? input).trim();
    if (!text || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    setLines((prev) => [...prev, { who: "HANDLER", text }]);
    wsRef.current.send(JSON.stringify({ type: "prompt", voicePrompt: text }));
    if (!override) setInput("");
  };

  const pressDtmf = (digit: string) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    setLines((prev) => [...prev, { who: "PROTOCOL", text: `DTMF KEYPAD PRESSED: [${digit}] -> {type:'dtmf', digit:'${digit}'}` }]);
    wsRef.current.send(JSON.stringify({ type: "dtmf", digit }));
  };

  const sendInterrupt = () => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    wsRef.current.send(JSON.stringify({ type: "interrupt", utteranceUntilInterrupt: streamBufRef.current || "mid-sentence" }));
    streamBufRef.current = "";
  };

  return (
    <div className="wrap">
      <header className="hdr">
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div style={{ width: 42, height: 42, borderRadius: 11, background: "linear-gradient(135deg,#b81327,#f22f46)", display: "grid", placeItems: "center" }}>
            <Radio size={22} color="#fff" />
          </div>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 9, flexWrap: "wrap" }}>
              <h1 style={{ margin: 0, fontSize: 20 }}>BLACKOUT PROTOCOL · Live Voice-First Heist NPC</h1>
              <span className="pill">Twilio Voice AI Hackathon · Track 2 ($30k · 10 Winners)</span>
            </div>
            <div style={{ fontSize: 12.5, color: "var(--muted)", marginTop: 3 }}>
              Native <span className="mono">&lt;ConversationRelay&gt;</span> TwiML + Real-Time WebSocket · Barge-In <span className="mono">interrupt</span> · Live DTMF Vault Hacking
            </div>
          </div>
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <label style={{ fontSize: 12, color: "var(--muted)", display: "flex", alignItems: "center", gap: 5 }}>
            <input type="checkbox" checked={speakAloud} onChange={(e) => setSpeakAloud(e.target.checked)} /> Browser Voice TTS
          </label>
          {!connected ? (
            <button className="btn btn-call" onClick={connectCall}><PhoneCall size={15} /> Dial VEX (Live WS)</button>
          ) : (
            <button className="btn" onClick={hangup}><PhoneOff size={15} /> Hang Up</button>
          )}
        </div>
      </header>

      <div className="grid">
        {/* Left: Live Phone Keypad & Mission State */}
        <div className="card">
          <h2 style={{ margin: "0 0 10px", fontSize: 15 }}>Encrypted Phone DTMF Keypad</h2>
          <div style={{ fontSize: 12, color: "var(--muted)" }}>
            Press <span className="mono">*</span> to jam floor cameras, <span className="mono">7-3-9-1</span> to hack the blast door, or <span className="mono">#</span> to reset buffer.
          </div>
          <div className="keypad">
            {KEYS.map((k) => (
              <button key={k} className="key-btn mono" disabled={!connected} onClick={() => pressDtmf(k)}>
                {k}
              </button>
            ))}
          </div>

          <button className="btn" style={{ width: "100%", marginTop: 10 }} disabled={!connected} onClick={sendInterrupt}>
            <Hand size={14} /> Trigger Barge-In Interrupt
          </button>

          {session && (
            <div style={{ marginTop: 14, padding: 12, borderRadius: 10, background: "var(--panel-2)", border: "1px solid var(--border)", fontSize: 12.5 }}>
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                <span>Sector</span>
                <strong className="mono" style={{ color: "var(--cyan)" }}>{session.sector}</strong>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                <span style={{ display: "flex", alignItems: "center", gap: 4 }}><ShieldAlert size={13} /> Alarm Level</span>
                <strong className="mono" style={{ color: session.alarm_level >= 70 ? "#f22f46" : "#f59e0b" }}>{session.alarm_level}%</strong>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                <span style={{ display: "flex", alignItems: "center", gap: 4 }}><Unlock size={13} /> Blast Door</span>
                <strong className="mono" style={{ color: session.security_door_unlocked ? "#10b981" : "#f59e0b" }}>
                  {session.security_door_unlocked ? "UNLOCKED" : `LOCKED [${session.dtmf_buffer || "----"}]`}
                </strong>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <span>Barge-Ins Handled</span>
                <strong className="mono">{session.interruptions_handled}</strong>
              </div>
            </div>
          )}
        </div>

        {/* Right: Live Transcript & ConversationRelay Stream */}
        <div className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", minHeight: 460 }}>
          <div>
            <h2 style={{ margin: "0 0 10px", fontSize: 15 }}>Live ConversationRelay Call Stream (<span className="mono">/ws/conversation-relay</span>)</h2>
            <div style={{ display: "grid", gap: 8, maxHeight: 330, overflowY: "auto", paddingRight: 4 }}>
              {lines.length === 0 && (
                <div style={{ padding: 28, textAlign: "center", color: "var(--muted)", border: "1px dashed var(--border)", borderRadius: 12 }}>
                  Click <strong>Dial VEX</strong> to open a live Twilio ConversationRelay WebSocket session — or point any real Twilio Phone Number webhook to <span className="mono">POST /twiml/voice</span>!
                </div>
              )}
              {lines.map((ln, idx) => (
                <div
                  key={idx}
                  style={{
                    padding: "9px 12px",
                    borderRadius: 10,
                    background: ln.who === "VEX" ? "rgba(242,47,70,0.1)" : ln.who === "HANDLER" ? "rgba(34,211,238,0.1)" : "#12090e",
                    border: "1px solid var(--border)",
                    fontSize: 13,
                  }}
                >
                  <strong className="mono" style={{ fontSize: 11, color: ln.who === "VEX" ? "#ff8a97" : ln.who === "HANDLER" ? "var(--cyan)" : "var(--amber)" }}>
                    {ln.who}:{" "}
                  </strong>
                  <span>{ln.text}</span>
                </div>
              ))}
            </div>
          </div>

          <div style={{ marginTop: 12 }}>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 8 }}>
              <button className="btn" style={{ fontSize: 11.5, padding: "5px 10px" }} disabled={!connected} onClick={() => sendVoicePrompt("Check the guard badge for the door code!")}>
                &quot;Check guard badge&quot;
              </button>
              <button className="btn" style={{ fontSize: 11.5, padding: "5px 10px" }} disabled={!connected} onClick={() => sendVoicePrompt("Hide behind the rack, patrol incoming!")}>
                &quot;Hide from patrol&quot;
              </button>
              <button className="btn" style={{ fontSize: 11.5, padding: "5px 10px" }} disabled={!connected} onClick={() => sendVoicePrompt("Take the roof zipline now!")}>
                &quot;Take roof zipline&quot;
              </button>
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              <input
                className="input"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && sendVoicePrompt()}
                placeholder="Speak to VEX over the encrypted line..."
                disabled={!connected}
              />
              <button className="btn btn-call" disabled={!connected} onClick={() => sendVoicePrompt()}>
                <Send size={14} /> Speak
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
