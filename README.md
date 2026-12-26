# 📞🔥 BLACKOUT PROTOCOL — Twilio ConversationRelay Voice-First Heist NPC

> **Twilio Voice AI Hackathon Submission (Track 2: The Voice-First NPC — $30,000 Cash Pool, 10 Cash Winners!)**  
> **Live Production Demo & Twilio Webhook**: https://blackout-protocol-twilio.sicimzuhal.workers.dev (`POST /twiml/voice` & `wss://.../ws/conversation-relay`)  
> Dial a live Twilio phone number and become the remote handler for **VEX**, a covert runner trapped inside a locked neon vault during a blackout. Built natively on **Twilio `<Connect><ConversationRelay>`** with real-time token streaming, instant barge-in `interrupt` cancellation, and **live phone-keypad DTMF vault hacking (`*` jams cameras, `7-3-9-1` unlocks the blast door!)**.

![BLACKOUT PROTOCOL Live Voice Console](docs/screenshot.png)

## Quickstart
```bash
cd backend
pip install -r requirements.txt
pytest -v
python -m uvicorn app.main:app --host 127.0.0.1 --port 8768
```
- **Twilio Webhook URL**: `POST https://<your-domain>/twiml/voice`
- **Live Browser Call Simulator**: `http://127.0.0.1:8768`
