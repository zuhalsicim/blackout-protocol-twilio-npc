# 🏆 SUBMISSION GUIDE — Twilio Voice AI Hackathon (Deadline: Jan 25, 2027 @ 5:00 PM PT)

**Prize Pool**: **$30,000 REAL CASH across 10 WINNERS!**  
- Track 2 (*The Voice-First NPC*): **$7,500 (1st)** · **$3,000 (2nd)**  
- **6 × $1,500 Cash Honorable Mentions** (EVEN an Honorable Mention buys an RTX 5080 or strong Gaming Laptop!!)  
**Devpost URL**: https://twilio.devpost.com/

---

## 10-Minute Live Phone Setup (Required by Twilio Rules!)

1. **Push Repo Publicly**:
   ```powershell
   cd "c:\Users\7600X PC\Downloads\TheUltimateGamingSetup\05-twilio-voice-npc-heist"
   git init; git add .; git commit -m "feat: BLACKOUT PROTOCOL Twilio ConversationRelay Voice-First NPC"
   gh repo create blackout-protocol-twilio-npc --public --source=. --push
   ```
2. **Deploy Free Public HTTPS + WSS Server**:
   - Deploy on Render (`render.yaml` + `Dockerfile` included) → gives you `https://<app>.onrender.com`.
   - Optionally add `LLM_API_KEY` (OpenAI / Groq / Gemini OpenAI-compat) in Render env vars for dynamic LLM banter (falls back cleanly with zero errors if omitted!).
3. **Wire Your Free Twilio Trial Phone Number (2 Minutes)**:
   - Sign up free at https://www.twilio.com/try-twilio (includes free trial balance + phone number!).
   - In Twilio Console → **Phone Numbers → Manage → Active Numbers → Voice Configuration**:
     - Set **A call comes in** → Webhook → `https://<app>.onrender.com/twiml/voice` (`HTTP POST`).
   - Enable **ConversationRelay** in Twilio Voice settings if prompted.
4. **Test by Calling Your Twilio Number & Record a 2.5-Minute Demo Video**:
   - Put your phone on speaker! Talk to **VEX**, interrupt him mid-sentence (showing real-time barge-in!), press **`*`** to jam the cameras, punch **`7-3-9-1`** on your phone keypad to pop the blast door, and guide him to the roof zipline!
   - Submit the live phone number + GitHub repo + YouTube video to Devpost under **Track 2: The Voice-First NPC**!
