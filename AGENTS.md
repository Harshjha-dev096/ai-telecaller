# AI Telecaller - Agent Guide

## Project Structure
- `app/main.py` - FastAPI app: API routes, Twilio webhooks, frontend serving
- `app/ws/voice_stream.py` - WebSocket handler: Deepgram STT, VAD, interrupt handling, audio playback
- `app/services/claude_service.py` - Claude AI streaming, lead DB persistence, meeting scheduling
- `app/services/tts_edge.py` - edge-tts streaming TTS (mulaw 8kHz)
- `app/services/auto_dialer.py` - Twilio call initiation, phone normalization (+91)
- `app/services/lead_importer.py` - Excel column-mapped lead import
- `app/database/db.py` - Leads table CRUD
- `app/database/meetings.py` - Meetings table CRUD (auto-created by AI during calls)
- `frontend/` - React + Vite + Tailwind admin dashboard (5 pages)

## Local Dev Commands
- Backend: `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`
- Frontend build: `cd frontend && npm run build`
- Frontend dev: `cd frontend && npm run dev` (runs on :5173 with API proxy)

## Twilio Setup
1. Buy a Twilio phone number
2. Set `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER` in `.env`
3. Set ngrok URL as `BASE_URL` and `PUBLIC_WS_URL` in `.env`
4. Configure Twilio phone's Voice webhook → `https://your-ngrok.ngrok-free.app/voice`
5. Test: `http://localhost:8000/make-call?to=+91XXXXXXXXXX`

## Key Design
- Twilio Media Streams sends raw mulaw/8000 audio over WebSocket
- Deepgram receives raw mulaw, returns transcripts
- edge-tts converts text to mulaw, sent back as media messages
- VAD cooldown (300ms) prevents AI echo from triggering barge-in
- WebSocket protocol: events `connected`, `start`, `media`, `mark`, `stop`, `clear`
- Phone auto-normalization: Indian numbers get `+91` prefix automatically
- Meeting scheduling: Claude outputs `schedule_meeting` JSON field → auto-saved to `meetings` table
- `call_now` param on lead creation auto-dials immediately
