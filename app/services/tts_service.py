import os
from typing import AsyncIterator

import httpx
from dotenv import load_dotenv

load_dotenv()

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "EXAVITQu4vr4xnSDxMaL")
# eleven_turbo_v2_5 is ~200ms faster than eleven_multilingual_v2 with similar Hindi quality
MODEL_ID = os.getenv("ELEVENLABS_MODEL_ID", "eleven_turbo_v2_5")
OUTPUT_FORMAT = os.getenv("ELEVENLABS_OUTPUT_FORMAT", "ulaw_8000")
# 4 = maximum latency optimization (0-4 scale)
TTS_OPTIMIZE_STREAMING_LATENCY = os.getenv("ELEVENLABS_OPTIMIZE_STREAMING_LATENCY", "4")

_client = httpx.AsyncClient(
    timeout=httpx.Timeout(connect=3.0, read=20.0, write=5.0, pool=5.0),
    limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
)


async def close_tts_client():
    await _client.aclose()


async def stream_text_to_mulaw(text: str) -> AsyncIterator[bytes]:
    """
    Stream raw 8 kHz mu-law audio from ElevenLabs.

    No disk writes, no transcoding — raw mulaw bytes only.
    Twilio Media Streams expects base64-encoded audio/x-mulaw at 8000 Hz.
    """
    if not ELEVENLABS_API_KEY:
        raise RuntimeError("ELEVENLABS_API_KEY is not configured")

    normalized_text = " ".join((text or "").split())
    if not normalized_text:
        return

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}/stream"
    headers = {
        "xi-api-key": ELEVENLABS_API_KEY,
        "Content-Type": "application/json",
        "Accept": "audio/mulaw",
    }
    payload = {
        "text": normalized_text,
        "model_id": MODEL_ID,
        "voice_settings": {
            "stability": 0.4,
            "similarity_boost": 0.7,
            "use_speaker_boost": False,
            "speed": 1.0,
        },
    }
    params = {
        "output_format": OUTPUT_FORMAT,
        "optimize_streaming_latency": TTS_OPTIMIZE_STREAMING_LATENCY,
    }

    async with _client.stream("POST", url, params=params, json=payload, headers=headers) as response:
        if response.status_code >= 400:
            body = await response.aread()
            raise RuntimeError(f"ElevenLabs TTS failed: {response.status_code} {body[:500]!r}")

        async for chunk in response.aiter_bytes():
            if chunk:
                yield chunk
