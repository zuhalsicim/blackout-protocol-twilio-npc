from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from .npc_engine import HeistSession, generate_vex_reply, process_dtmf_digit

app = FastAPI(
    title="BLACKOUT PROTOCOL — Twilio ConversationRelay Voice-First NPC",
    description="Twilio Voice AI Hackathon (Track 2: Voice-First NPC): Real-time ConversationRelay TwiML + WebSocket server with barge-in interruption handling and live DTMF keypad hacking.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ACTIVE_SESSIONS: dict[str, HeistSession] = {}


@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {"status": "ok", "npc": "VEX // BLACKOUT PROTOCOL", "active_calls": len(ACTIVE_SESSIONS)}


@app.post("/twiml/voice")
@app.get("/twiml/voice")
async def twiml_voice(request: Request) -> Response:
    """Official Twilio Voice webhook returning <Connect><ConversationRelay> TwiML."""
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or "localhost:8768"
    scheme = "wss" if request.headers.get("x-forwarded-proto") == "https" or request.url.scheme == "https" else "ws"
    ws_url = f"{scheme}://{host}/ws/conversation-relay"
    twiml = f'''<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <ConversationRelay
      url="{ws_url}"
      welcomeGreeting="Handler, thank goodness you picked up! This is Vex inside Vault B2, the lights just died and the blast door locked behind me. Ask me about the badge code or hit star to jam the cameras!"
      dtmfDetection="true"
      interruptible="true"
      voice="en-US-Journey-D"
      language="en-US"
    />
  </Connect>
</Response>'''
    return Response(content=twiml, media_type="application/xml")


@app.websocket("/ws/conversation-relay")
async def conversation_relay_ws(ws: WebSocket) -> None:
    """Implements Twilio ConversationRelay WebSocket protocol: setup, prompt, dtmf, interrupt, text."""
    await ws.accept()
    session = HeistSession(call_sid="local-sim")
    active_stream_task: asyncio.Task[None] | None = None

    async def send_spoken_response(reply_text: str, provider: str) -> None:
        # Stream token chunks just like production ConversationRelay for ultra-low TTS latency
        words = reply_text.split(" ")
        for idx, word in enumerate(words):
            is_last = idx == len(words) - 1
            token = word if is_last else word + " "
            await ws.send_json({"type": "text", "token": token, "last": is_last})
            await asyncio.sleep(0.012)
        await ws.send_json({"type": "state", "provider": provider, "session": session.to_dict()})

    try:
        while True:
            raw = await ws.receive_text()
            msg = json.loads(raw)
            ev_type = msg.get("type", "")

            if ev_type == "setup":
                call_sid = str(msg.get("callSid") or f"sim-{id(ws)}")
                session = HeistSession(call_sid=call_sid)
                ACTIVE_SESSIONS[call_sid] = session
                await ws.send_json({"type": "state", "provider": "setup", "session": session.to_dict()})

            elif ev_type == "interrupt":
                # True barge-in handling: immediately cancel any in-flight token stream!
                if active_stream_task and not active_stream_task.done():
                    active_stream_task.cancel()
                session.interruptions_handled += 1
                utterance_until = msg.get("utteranceUntilInterrupt", "")
                await ws.send_json(
                    {
                        "type": "interrupt_ack",
                        "interruptions_handled": session.interruptions_handled,
                        "truncated_at": utterance_until,
                        "session": session.to_dict(),
                    }
                )

            elif ev_type == "dtmf":
                if active_stream_task and not active_stream_task.done():
                    active_stream_task.cancel()
                digit = str(msg.get("digit", ""))
                reply = process_dtmf_digit(session, digit)
                active_stream_task = asyncio.create_task(send_spoken_response(reply, "dtmf-keypad-controller"))

            elif ev_type == "prompt":
                if active_stream_task and not active_stream_task.done():
                    active_stream_task.cancel()
                voice_prompt = str(msg.get("voicePrompt") or "").strip()
                if not voice_prompt:
                    continue
                reply, provider = await generate_vex_reply(session, voice_prompt)
                active_stream_task = asyncio.create_task(send_spoken_response(reply, provider))

    except WebSocketDisconnect:
        if active_stream_task and not active_stream_task.done():
            active_stream_task.cancel()
        ACTIVE_SESSIONS.pop(session.call_sid, None)


_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=_FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str) -> FileResponse:
        candidate = _FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(_FRONTEND_DIST / "index.html")
