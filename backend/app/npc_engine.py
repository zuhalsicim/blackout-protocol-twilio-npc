from __future__ import annotations

from dataclasses import dataclass, field
import os
from typing import Any

import httpx


@dataclass
class HeistSession:
    call_sid: str
    sector: str = "SERVER_VAULT_B2"
    alarm_level: int = 25  # 0..100
    security_door_unlocked: bool = False
    vault_code: str = "7391"
    dtmf_buffer: str = ""
    turns: int = 0
    interruptions_handled: int = 0
    extracted: bool = False
    failed: bool = False
    history: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "call_sid": self.call_sid,
            "sector": self.sector,
            "alarm_level": self.alarm_level,
            "security_door_unlocked": self.security_door_unlocked,
            "vault_code_hint": "7-3-9-1 (spoken in-world when player asks about the sticky note / badge)",
            "dtmf_buffer": self.dtmf_buffer,
            "turns": self.turns,
            "interruptions_handled": self.interruptions_handled,
            "extracted": self.extracted,
            "failed": self.failed,
        }


def build_vex_system_prompt(session: HeistSession) -> str:
    return (
        "You are VEX, a witty but stressed-out covert runner calling your remote handler on an encrypted phone line "
        "during a live blackout inside Neon Spire Vault B2. "
        "VOICE RULES: Respond in 1 to 2 short, natural spoken sentences (under 30 words). NEVER use markdown, bullet points, "
        "asterisks, or emojis because your reply is spoken live via Twilio ConversationRelay TTS. "
        f"CURRENT STATE: Sector={session.sector}, Alarm={session.alarm_level}%, DoorUnlocked={session.security_door_unlocked}, "
        f"Extracted={session.extracted}. "
        "The blast door keypad code is 7-3-9-1 (hidden on the guard's badge next to the server rack). "
        "Encourage the caller to punch digits on their phone keypad (DTMF) to override the door, or tell you whether to take "
        "the ventilation shaft or elevator once unlocked."
    )


def process_dtmf_digit(session: HeistSession, digit: str) -> str:
    """Handle live Twilio ConversationRelay DTMF keypad presses during the phone call."""
    if digit == "#":
        session.dtmf_buffer = ""
        return "Okay, I cleared the keypad buffer. Hit me with the four digits again, fast."

    if digit == "*":
        session.alarm_level = max(10, session.alarm_level - 15)
        return f"Nice, that jammed the floor camera! Alarm dropped to {session.alarm_level} percent. Still need the four-digit door code."

    if digit.isdigit():
        session.dtmf_buffer = (session.dtmf_buffer + digit)[-4:]
        if session.dtmf_buffer == session.vault_code:
            session.security_door_unlocked = True
            session.sector = "EXTRACTION_ROOF_ACCESS"
            session.alarm_level = max(15, session.alarm_level - 20)
            return (
                "Boom! Green light, the blast door just hissed open! I'm sprinting into the stairwell—should I take "
                "the roof zipline or the cargo lift?"
            )
        if len(session.dtmf_buffer) == 4:
            session.alarm_level = min(100, session.alarm_level + 18)
            bad = session.dtmf_buffer
            session.dtmf_buffer = ""
            if session.alarm_level >= 100:
                session.failed = True
                return f"Code {bad} tripped the lockdown! Security shutters just slammed—we're burned, abort line!"
            return (
                f"Red flash! {bad} failed and spiked the alarm to {session.alarm_level} percent. "
                "Check the guard badge digits—seven, three, nine, one!"
            )
        return f"Got digit {digit}, that's {len(session.dtmf_buffer)} of four. Keep punching!"

    return "Line crackled on that key—give me digits zero through nine or star to jam cameras."


def deterministic_vex_reply(session: HeistSession, utterance: str) -> str:
    """Zero-latency natural voice NPC brain (used if no external LLM key is configured or as ultra-fast fallback)."""
    text = utterance.lower().strip()
    session.turns += 1

    if session.extracted:
        return "I'm already airborne on the extraction rig! Drinks are on me back in Zurich—cleanest op of the year."

    if session.failed:
        return "Lockdown sealed the floor, handler. Hang up and redial to run the op fresh!"

    if any(k in text for k in ("code", "pin", "badge", "password", "number", "keypad", "digit")):
        return (
            "Hold on, shining my watch light on the security badge... got it! Seven, three, nine, one. "
            "Punch 7-3-9-1 on your phone keypad right now while I hold the relay!"
        )

    if any(k in text for k in ("camera", "alarm", "guard", "patrol", "quiet", "hide", "jam")):
        session.alarm_level = max(10, session.alarm_level - 12)
        return (
            f"Ducking behind rack four, footsteps are passing... alarm eased to {session.alarm_level} percent. "
            "Press star on your keypad to jam the camera, or punch 7-3-9-1 for the door."
        )

    if session.security_door_unlocked and any(k in text for k in ("roof", "zip", "zipline", "helicopter", "top")):
        session.extracted = True
        session.sector = "EXTRACTED_CLEAR"
        return (
            "Clipping onto the roof zipline now—wind's crazy up here! I'm clear of the spire with the drive intact. "
            "Mission accomplished, handler!"
        )

    if session.security_door_unlocked and any(k in text for k in ("lift", "elevator", "cargo", "stairs")):
        session.extracted = True
        session.sector = "EXTRACTED_CLEAR"
        return (
            "Jumping into the cargo lift and cutting the beacon... doors opening at street level right now. "
            "I'm out clean, handler—stellar call!"
        )

    if not session.security_door_unlocked:
        session.alarm_level = min(95, session.alarm_level + 8)
        return (
            f"Copy that, I'm pinned behind the server rack and the alarm's ticking at {session.alarm_level} percent. "
            "Ask me to check the guard badge for the code, or punch 7-3-9-1 on your keypad to pop this door!"
        )

    return "Blast door is wide open! Tell me fast—do I take the roof zipline or the cargo lift?"


async def generate_vex_reply(session: HeistSession, utterance: str) -> tuple[str, str]:
    """Use BYOK OpenAI-compatible LLM when configured, with seamless sub-10ms voice fallback."""
    api_key = os.environ.get("LLM_API_KEY", "").strip()
    base_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")

    # Apply deterministic state transitions first so world state always stays coherent
    fallback_reply = deterministic_vex_reply(session, utterance)
    session.history.append({"role": "user", "content": utterance})

    if not api_key:
        session.history.append({"role": "assistant", "content": fallback_reply})
        return fallback_reply, "deterministic-voice-engine"

    try:
        messages = [{"role": "system", "content": build_vex_system_prompt(session)}] + session.history[-8:]
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"model": model, "messages": messages, "temperature": 0.7, "max_tokens": 90},
            )
            r.raise_for_status()
            reply = ((r.json().get("choices") or [{}])[0].get("message") or {}).get("content", "").strip()
            reply = reply.replace("*", "").replace("#", "").replace("\n", " ").strip()
            if reply:
                session.history.append({"role": "assistant", "content": reply})
                return reply, f"llm:{model}"
    except Exception:
        pass

    session.history.append({"role": "assistant", "content": fallback_reply})
    return fallback_reply, "deterministic-voice-fallback"
