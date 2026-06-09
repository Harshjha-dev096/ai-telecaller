import audioop
import os
from typing import AsyncIterator

import edge_tts
import miniaudio
from dotenv import load_dotenv

load_dotenv()

# Voice options (edge-tts):
#   hi-IN-SwaraNeural            — Hindi (female), best for pure Hindi
#   en-IN-NeerjaExpressiveNeural — English India (female), expressive/natural for Hinglish  ★ recommended
#   en-IN-NeerjaNeural           — English India (female), standard
#   hi-IN-MadhurNeural           — Hindi (male)
VOICE = os.getenv("EDGE_TTS_VOICE", "hi-IN-SwaraNeural")
OUTPUT_RATE = 8000
CHUNK_BYTES = 160

# How many PCM samples to trim from start to skip decoder artifacts (~120ms at 8kHz)
TRIM_PCM_SAMPLES = 960


async def stream_text_to_mulaw(text: str) -> AsyncIterator[bytes]:
    normalized_text = " ".join((text or "").split())
    if not normalized_text:
        return

    communicate = edge_tts.Communicate(
        normalized_text,
        VOICE,
        rate="+5%",
        pitch="+0Hz",
    )
    mp3_chunks: list[bytes] = []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            mp3_chunks.append(chunk["data"])

    if not mp3_chunks:
        return

    mp3_data = b"".join(mp3_chunks)
    remaining_trim = TRIM_PCM_SAMPLES

    for pcm_chunk in miniaudio.stream_memory(
        mp3_data,
        output_format=miniaudio.SampleFormat.SIGNED16,
        nchannels=1,
        sample_rate=OUTPUT_RATE,
        frames_to_read=640,
    ):
        pcm_bytes = pcm_chunk.tobytes()

        if remaining_trim > 0:
            frame_samples = len(pcm_bytes) // 2
            if frame_samples <= remaining_trim:
                remaining_trim -= frame_samples
                continue
            skip_bytes = remaining_trim * 2
            pcm_bytes = pcm_bytes[skip_bytes:]
            remaining_trim = 0

        mulaw = audioop.lin2ulaw(pcm_bytes, 2)
        for i in range(0, len(mulaw), CHUNK_BYTES):
            yield mulaw[i:i + CHUNK_BYTES]
