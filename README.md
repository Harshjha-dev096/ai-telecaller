# AI Telecaller System

Realtime FastAPI telecaller using Twilio bidirectional Media Streams, Deepgram
live STT, Claude, and ElevenLabs streaming TTS.

## Voice Architecture

- `/voice` returns TwiML with `<Connect><Stream>` to `/ws/voice`.
- Incoming Twilio audio stays as raw `mulaw/8000` and is streamed directly to
  Deepgram.
- ElevenLabs returns `ulaw_8000` audio and the app streams it back to Twilio as
  `media` WebSocket messages.
- No recordings, temporary wav/mp3 files, polling redirects, or blocking TwiML
  waits are used in the realtime call path.

## Interruption Handling

The WebSocket session listens while speaking. A lightweight in-process VAD
detects caller speech on inbound audio, cancels active Claude/TTS/playback work,
sends Twilio `clear`, drains playback queues, and returns to listening mode.

Latency logs are emitted for every completed turn:

```text
STT: 280ms
LLM First Token: 420ms
TTS First Audio: 310ms
Playback Start: 120ms
TOTAL: 1.13s
```

## Required Environment

| Variable | Required | Default | Notes |
|---|---|---|---|
| `BASE_URL` | ✅ | — | Public HTTPS domain (e.g. `https://yourdomain.com`) |
| `PUBLIC_WS_URL` | — | derived | Override WebSocket URL (`wss://yourdomain.com/ws/voice`) |
| `TWILIO_ACCOUNT_SID` | ✅ | — | |
| `TWILIO_AUTH_TOKEN` | ✅ | — | |
| `TWILIO_PHONE_NUMBER` | ✅ | — | |
| `DEEPGRAM_API_KEY` | ✅ | — | |
| `CLAUDE_API_KEY` | ✅ | — | |
| `ELEVENLABS_API_KEY` | ✅ | — | |
| `ELEVENLABS_VOICE_ID` | — | `EXAVITQu4vr4xnSDxMaL` | |
| `ELEVENLABS_MODEL_ID` | — | `eleven_turbo_v2_5` | Turbo for lowest latency |
| `CLAUDE_MODEL` | — | `claude-sonnet-4-6` | |
| `DEEPGRAM_MODEL` | — | `nova-2` | |
| `DEEPGRAM_LANGUAGE` | — | `hi` | |
| `DEEPGRAM_ENDPOINTING_MS` | — | `250` | ms before treating silence as turn end |
| `VAD_RMS_THRESHOLD` | — | `650` | Raise if echo false-triggers, lower for quiet callers |
| `VAD_AI_COOLDOWN_MS` | — | `300` | Suppress VAD interrupt for N ms after AI starts speaking |
| `PLAYBACK_PREBUFFER_CHUNKS` | — | `5` | Chunks sent immediately before real-time pacing |
| `MIN_TRANSCRIPT_WORDS` | — | `3` | Skip STT results shorter than N words (filler/fragments) |
| `ALLOW_INSECURE_WS` | — | `false` | Set `true` only for local http tunnel testing |

`BASE_URL` must be public HTTPS — Twilio Media Streams require `wss://`.
