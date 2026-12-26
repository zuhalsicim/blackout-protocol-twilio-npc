from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_twiml_conversation_relay_xml() -> None:
    r = client.post("/twiml/voice")
    assert r.status_code == 200
    assert "application/xml" in r.headers["content-type"]
    assert "<ConversationRelay" in r.text
    assert 'dtmfDetection="true"' in r.text
    assert 'interruptible="true"' in r.text


def test_conversation_relay_websocket_full_heist_and_barge_in() -> None:
    with client.websocket_connect("/ws/conversation-relay") as ws:
        ws.send_json({"type": "setup", "callSid": "CA-TEST-001"})
        st = ws.receive_json()
        assert st["type"] == "state"
        assert st["session"]["security_door_unlocked"] is False

        # Ask for badge code via voice prompt
        ws.send_json({"type": "prompt", "voicePrompt": "Vex, check the guard badge for the door code!"})
        tokens = []
        while True:
            msg = ws.receive_json()
            if msg["type"] == "text":
                tokens.append(msg["token"])
            elif msg["type"] == "state":
                break
        spoken = "".join(tokens)
        assert "7-3-9-1" in spoken or "seven" in spoken.lower()

        # Simulate caller barge-in interruption
        ws.send_json({"type": "interrupt", "utteranceUntilInterrupt": "Hold on"})
        ack = ws.receive_json()
        assert ack["type"] == "interrupt_ack"
        assert ack["interruptions_handled"] == 1

        # Punch 4-digit DTMF keypad override 7-3-9-1
        last_session = {}
        for d in "7391":
            ws.send_json({"type": "dtmf", "digit": d})
            while True:
                msg = ws.receive_json()
                if msg["type"] == "state":
                    last_session = msg["session"]
                    break
        assert last_session["security_door_unlocked"] is True

        # Direct Vex to roof zipline for extraction
        ws.send_json({"type": "prompt", "voicePrompt": "Take the roof zipline now!"})
        while True:
            msg = ws.receive_json()
            if msg["type"] == "state":
                assert msg["session"]["extracted"] is True
                break
