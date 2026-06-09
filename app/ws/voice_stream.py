import asyncio
import base64
import json
import os
import sys
import time
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlencode

sys.stdout.reconfigure(encoding="utf-8")
sys.stdout.flush()  # force initial flush

import websockets
from dotenv import load_dotenv
from fastapi import WebSocket, WebSocketDisconnect

from app.services.claude_service import INITIAL_GREETING, ask_claude_realtime
from app.services.tts_edge import stream_text_to_mulaw

load_dotenv()

DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")
DEEPGRAM_MODEL = os.getenv("DEEPGRAM_MODEL", "nova-2")
DEEPGRAM_LANGUAGE = os.getenv("DEEPGRAM_LANGUAGE", "hi")
DEEPGRAM_ENDPOINTING_MS = int(os.getenv("DEEPGRAM_ENDPOINTING_MS", "250"))

TWILIO_CHUNK_BYTES = int(os.getenv("TWILIO_CHUNK_BYTES", "160"))
TWILIO_CHUNK_SECONDS = TWILIO_CHUNK_BYTES / 8000

# Send first N chunks immediately before real-time pacing kicks in.
# 5 chunks = 100ms of pre-buffered audio — reduces perceived start latency.
PLAYBACK_PREBUFFER_CHUNKS = int(os.getenv("PLAYBACK_PREBUFFER_CHUNKS", "5"))

VAD_RMS_THRESHOLD = int(os.getenv("VAD_RMS_THRESHOLD", "650"))
# Require this many consecutive high-RMS chunks before declaring speech.
# 4 chunks = 80ms sustained — filters breathing, sneezes, throat clears (brief spikes).
VAD_START_CHUNKS = int(os.getenv("VAD_START_CHUNKS", "4"))
VAD_STOP_CHUNKS = int(os.getenv("VAD_STOP_CHUNKS", "15"))

# Suppress VAD interrupt for this many ms after AI starts speaking.
# Prevents the AI's own audio echoing back through the caller's mic.
VAD_AI_COOLDOWN_MS = int(os.getenv("VAD_AI_COOLDOWN_MS", "2000"))

# Ignore transcript fragments shorter than this many words — filters filler sounds
# like "haan", "hmm", or partial speech caught mid-sentence before endpointing.
MIN_TRANSCRIPT_WORDS = int(os.getenv("MIN_TRANSCRIPT_WORDS", "1"))

# Deepgram reconnect
_DG_RECONNECT_DELAY_MIN = 0.2
_DG_RECONNECT_DELAY_MAX = 3.0


@dataclass
class TurnLatency:
    speech_started_at: float
    stt_final_at: Optional[float] = None
    llm_started_at: Optional[float] = None
    llm_first_token_at: Optional[float] = None
    tts_started_at: Optional[float] = None
    tts_first_audio_at: Optional[float] = None
    playback_start_at: Optional[float] = None

    @staticmethod
    def _ms(start: Optional[float], end: Optional[float]) -> str:
        if start is None or end is None:
            return "n/a"
        return f"{(end - start) * 1000:.0f}ms"

    def log(self, call_sid: str, transcript: str):
        total = self._ms(self.speech_started_at, self.playback_start_at)
        print(
            f"\n[LATENCY] call_sid={call_sid} transcript={transcript!r}\n"
            f"  STT:             {self._ms(self.speech_started_at, self.stt_final_at)}\n"
            f"  LLM First Token: {self._ms(self.llm_started_at, self.llm_first_token_at)}\n"
            f"  LLM Total:       {self._ms(self.llm_started_at, self.tts_started_at)}\n"
            f"  TTS First Audio: {self._ms(self.tts_started_at, self.tts_first_audio_at)}\n"
            f"  Playback Start:  {self._ms(self.tts_first_audio_at, self.playback_start_at)}\n"
            f"  TOTAL:           {total}"
        )


class VoiceActivityDetector:
    def __init__(self):
        self._speech_chunks = 0
        self._silence_chunks = 0
        self.in_speech = False
        self.utterance_started_at: Optional[float] = None
        self._candidate_started_at: Optional[float] = None

    def accept(self, mulaw: bytes) -> bool:
        """Returns True on speech-start rising edge."""
        now = time.perf_counter()
        rms = self._mulaw_rms(mulaw)
        speech_like = rms >= VAD_RMS_THRESHOLD

        if speech_like:
            self._silence_chunks = 0
            self._speech_chunks += 1
            if self._candidate_started_at is None:
                self._candidate_started_at = now
            if not self.in_speech and self._speech_chunks >= VAD_START_CHUNKS:
                self.in_speech = True
                self.utterance_started_at = self._candidate_started_at or now
                return True
            return False

        self._speech_chunks = 0
        self._candidate_started_at = None
        if self.in_speech:
            self._silence_chunks += 1
            if self._silence_chunks >= VAD_STOP_CHUNKS:
                self.in_speech = False
                self._silence_chunks = 0
        return False

    def reset_utterance(self):
        self._speech_chunks = 0
        self._silence_chunks = 0
        self.in_speech = False
        self.utterance_started_at = None
        self._candidate_started_at = None

    @staticmethod
    def _mulaw_rms(mulaw: bytes) -> float:
        if not mulaw:
            return 0.0
        total = sum(VoiceActivityDetector._mulaw_to_pcm16(b) ** 2 for b in mulaw)
        return (total / len(mulaw)) ** 0.5

    @staticmethod
    def _mulaw_to_pcm16(sample: int) -> int:
        value = (~sample) & 0xFF
        sign = value & 0x80
        exponent = (value >> 4) & 0x07
        mantissa = value & 0x0F
        pcm = ((mantissa << 3) + 0x84) << exponent
        pcm -= 0x84
        return -pcm if sign else pcm


class RealtimeCallSession:
    def __init__(self, websocket: WebSocket):
        self.websocket = websocket
        self.stream_sid = ""
        self.call_sid = ""
        self.phone = ""

        self.stop_event = asyncio.Event()
        self.send_lock = asyncio.Lock()
        self.inbound_audio: asyncio.Queue[bytes] = asyncio.Queue(maxsize=250)
        self.vad = VoiceActivityDetector()

        self.speaking = False
        self._ai_speaking_since: Optional[float] = None
        self._ai_just_stopped_at: Optional[float] = None
        self._greeting_done = False  # block all interrupts until greeting finishes
        self.response_task: Optional[asyncio.Task] = None
        self.playback_task: Optional[asyncio.Task] = None
        self.interrupt_generation = 0

    async def run(self):
        await self.websocket.accept()
        print("[TWILIO] WebSocket connected")

        stt_task = asyncio.create_task(self._deepgram_loop(), name="deepgram-loop")
        receive_task = asyncio.create_task(self._twilio_receive_loop(), name="twilio-receive")

        done, pending = await asyncio.wait(
            {stt_task, receive_task},
            return_when=asyncio.FIRST_COMPLETED,
        )
        self.stop_event.set()

        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)

        for task in done:
            if not task.cancelled() and task.exception():
                print(f"[SESSION] Task error: {task.exception()}")

        await self._cancel_response(send_clear=False)
        print(f"[TWILIO] WebSocket closed call_sid={self.call_sid}")

    async def _twilio_receive_loop(self):
        try:
            while not self.stop_event.is_set():
                raw_message = await self.websocket.receive_text()
                message = json.loads(raw_message)
                event = message.get("event")

                if event == "connected":
                    pass  # Twilio handshake — no action needed
                elif event == "start":
                    await self._handle_start(message)
                elif event == "media":
                    await self._handle_media(message)
                elif event == "mark":
                    pass  # mark acknowledgements — no action needed
                elif event == "stop":
                    print(f"[TWILIO] stop call_sid={self.call_sid}")
                    self.stop_event.set()
                    return

        except WebSocketDisconnect:
            self.stop_event.set()
        except Exception as exc:
            self.stop_event.set()
            print(f"[TWILIO] receive error: {exc}")
            raise

    async def _handle_start(self, message: dict):
        start = message.get("start", {})
        self.stream_sid = start.get("streamSid") or message.get("streamSid", "")
        self.call_sid = start.get("callSid", "")

        params = start.get("customParameters") or {}
        self.phone = params.get("phone", "") or start.get("to", "") or "unknown"

        media_format = start.get("mediaFormat", {})
        print(
            f"[TWILIO] start call_sid={self.call_sid} stream_sid={self.stream_sid} "
            f"phone={self.phone} media={media_format}"
        )

        self.playback_task = asyncio.create_task(
            self._play_text(INITIAL_GREETING, metrics=None, label="greeting"),
            name="initial-greeting",
        )

    async def _handle_media(self, message: dict):
        payload = message.get("media", {}).get("payload")
        if not payload:
            return

        audio = base64.b64decode(payload)
        self._enqueue_inbound_audio(audio)

        # Local VAD is disabled — it falsely triggers on phone-line echo.
        # Barge-in is handled entirely via Deepgram transcripts (see _handle_final_transcript).
        # Deepgram's server-side VAD is far more accurate at distinguishing
        # real speech from echo/line noise.

    def _enqueue_inbound_audio(self, audio: bytes):
        try:
            self.inbound_audio.put_nowait(audio)
        except asyncio.QueueFull:
            try:
                self.inbound_audio.get_nowait()
            except asyncio.QueueEmpty:
                pass
            self.inbound_audio.put_nowait(audio)

    async def _deepgram_loop(self):
        if not DEEPGRAM_API_KEY:
            print("[DEEPGRAM] DEEPGRAM_API_KEY not configured — STT disabled")
            await self.stop_event.wait()
            return

        delay = _DG_RECONNECT_DELAY_MIN
        while not self.stop_event.is_set():
            dg_ws = None
            try:
                dg_ws = await self._connect_deepgram()
                print("[DEEPGRAM] live stream connected")
                delay = _DG_RECONNECT_DELAY_MIN  # reset backoff on success

                sender = asyncio.create_task(self._deepgram_sender(dg_ws))
                receiver = asyncio.create_task(self._deepgram_receiver(dg_ws))

                done, pending = await asyncio.wait(
                    {sender, receiver},
                    return_when=asyncio.FIRST_COMPLETED,
                )
                for task in pending:
                    task.cancel()
                await asyncio.gather(*pending, return_exceptions=True)

                for task in done:
                    if not task.cancelled() and task.exception():
                        raise task.exception()

            except asyncio.CancelledError:
                raise
            except Exception as exc:
                if not self.stop_event.is_set():
                    print(f"[DEEPGRAM] stream error, reconnecting in {delay:.1f}s: {exc}")
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, _DG_RECONNECT_DELAY_MAX)
            finally:
                if dg_ws:
                    try:
                        await dg_ws.close()
                    except Exception:
                        pass

    async def _connect_deepgram(self):
        query = urlencode({
            "model": DEEPGRAM_MODEL,
            "language": DEEPGRAM_LANGUAGE,
            "encoding": "mulaw",
            "sample_rate": "8000",
            "channels": "1",
            "interim_results": "true",
            "endpointing": str(DEEPGRAM_ENDPOINTING_MS),
            "vad_events": "true",
            "smart_format": "true",
        })
        url = f"wss://api.deepgram.com/v1/listen?{query}"
        headers = {"Authorization": f"Token {DEEPGRAM_API_KEY}"}
        try:
            return await websockets.connect(url, additional_headers=headers)
        except TypeError:
            return await websockets.connect(url, extra_headers=headers)

    async def _deepgram_sender(self, dg_ws):
        while not self.stop_event.is_set():
            try:
                audio = await asyncio.wait_for(self.inbound_audio.get(), timeout=5.0)
                await dg_ws.send(audio)
            except asyncio.TimeoutError:
                await dg_ws.send(json.dumps({"type": "KeepAlive"}))

    async def _deepgram_receiver(self, dg_ws):
        async for raw_message in dg_ws:
            if self.stop_event.is_set():
                return

            message = json.loads(raw_message)
            msg_type = message.get("type")
            if msg_type not in ("Results", "UtteranceEnd"):
                continue

            transcript = self._extract_transcript(message)
            if not transcript:
                continue

            is_final = bool(message.get("is_final") or message.get("speech_final"))
            if is_final:
                await self._handle_final_transcript(transcript)

    @staticmethod
    def _extract_transcript(message: dict) -> str:
        try:
            return (
                message.get("channel", {})
                .get("alternatives", [{}])[0]
                .get("transcript", "")
                .strip()
            )
        except Exception:
            return ""

    async def _handle_final_transcript(self, transcript: str):
        if len(transcript.split()) < MIN_TRANSCRIPT_WORDS:
            print(f"[STT] Fragment too short, skipping: {transcript!r}")
            return

        speech_started_at = self.vad.utterance_started_at or time.perf_counter()
        metrics = TurnLatency(
            speech_started_at=speech_started_at,
            stt_final_at=time.perf_counter(),
        )
        self.vad.reset_utterance()

        print(f"[USER] {transcript}")
        await self._cancel_response(send_clear=True)

        self.response_task = asyncio.create_task(
            self._respond_to_transcript(transcript, metrics),
            name=f"respond-{self.call_sid}",
        )

    async def _respond_to_transcript(self, transcript: str, metrics: TurnLatency):
        generation = self.interrupt_generation
        try:
            ai_reply = await ask_claude_realtime(
                phone_number=self.phone,
                user_message=transcript,
                metrics=metrics,
            )
            if generation != self.interrupt_generation or self.stop_event.is_set():
                return

            self.playback_task = asyncio.create_task(
                self._play_text(ai_reply, metrics=metrics, label="reply"),
                name=f"playback-{self.call_sid}",
            )
            await self.playback_task
            metrics.log(self.call_sid, transcript)

        except asyncio.CancelledError:
            raise
        except Exception as exc:
            print(f"[SESSION] response error: {exc}")

    async def _play_text(self, text: str, metrics: Optional[TurnLatency], label: str):
        if not self.stream_sid:
            return

        self.speaking = True
        self._ai_speaking_since = time.perf_counter()
        audio_queue: asyncio.Queue[Optional[bytes]] = asyncio.Queue(maxsize=50)

        producer = asyncio.create_task(
            self._tts_producer(text, audio_queue, metrics),
            name="tts-producer",
        )
        consumer = asyncio.create_task(
            self._twilio_playback_consumer(audio_queue, metrics, label),
            name="tts-consumer",
        )

        try:
            done, pending = await asyncio.wait(
                {producer, consumer},
                return_when=asyncio.FIRST_EXCEPTION,
            )
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            for task in done:
                if not task.cancelled() and task.exception():
                    raise task.exception()

        except asyncio.CancelledError:
            producer.cancel()
            consumer.cancel()
            await asyncio.gather(producer, consumer, return_exceptions=True)
            self._drain_queue(audio_queue)
            raise
        finally:
            self.speaking = False
            self._ai_just_stopped_at = time.perf_counter()
            if label == "greeting":
                self._greeting_done = True

    async def _tts_producer(
        self, text: str, audio_queue: asyncio.Queue, metrics: Optional[TurnLatency]
    ):
        buffer = b""
        first_audio = False
        completed = False
        if metrics:
            metrics.tts_started_at = time.perf_counter()

        try:
            async for audio in stream_text_to_mulaw(text):
                if not first_audio:
                    first_audio = True
                    if metrics:
                        metrics.tts_first_audio_at = time.perf_counter()

                buffer += audio
                while len(buffer) >= TWILIO_CHUNK_BYTES:
                    await audio_queue.put(buffer[:TWILIO_CHUNK_BYTES])
                    buffer = buffer[TWILIO_CHUNK_BYTES:]

            if buffer:
                # Pad last chunk with mulaw silence (0xFF)
                await audio_queue.put(buffer.ljust(TWILIO_CHUNK_BYTES, b"\xff"))
            await audio_queue.put(None)
            completed = True
        finally:
            if not completed:
                try:
                    audio_queue.put_nowait(None)
                except asyncio.QueueFull:
                    pass

    async def _twilio_playback_consumer(
        self,
        audio_queue: asyncio.Queue,
        metrics: Optional[TurnLatency],
        label: str,
    ):
        first_chunk = True
        chunks_sent = 0
        mark_name = f"{label}-{int(time.time() * 1000)}"

        while not self.stop_event.is_set():
            chunk = await audio_queue.get()
            if chunk is None:
                await self._send_mark(mark_name)
                return

            if first_chunk:
                first_chunk = False
                if metrics:
                    metrics.playback_start_at = time.perf_counter()

            await self._send_media(chunk)
            chunks_sent += 1

            # Pre-buffer first N chunks without pacing to reduce start latency.
            # After that, pace at real-time (20ms per 160-byte mulaw chunk).
            if chunks_sent > PLAYBACK_PREBUFFER_CHUNKS:
                await asyncio.sleep(TWILIO_CHUNK_SECONDS)

    async def _interrupt(self, reason: str):
        self.interrupt_generation += 1
        print(f"[INTERRUPT] {reason} gen={self.interrupt_generation} call_sid={self.call_sid}")
        await self._cancel_response(send_clear=True)

    async def _cancel_response(self, send_clear: bool):
        pending = []

        task = self.response_task
        if task and not task.done() and task is not asyncio.current_task():
            task.cancel()
            pending.append(task)

        playback = self.playback_task
        if playback and not playback.done() and playback is not asyncio.current_task():
            playback.cancel()
            pending.append(playback)

        if send_clear and self.stream_sid:
            await self._send_clear()

        if pending:
            await asyncio.gather(*pending, return_exceptions=True)

    async def _send_media(self, chunk: bytes):
        payload = base64.b64encode(chunk).decode("ascii")
        await self._send_json({
            "event": "media",
            "streamSid": self.stream_sid,
            "media": {"payload": payload},
        })

    async def _send_mark(self, name: str):
        await self._send_json({
            "event": "mark",
            "streamSid": self.stream_sid,
            "mark": {"name": name},
        })

    async def _send_clear(self):
        await self._send_json({
            "event": "clear",
            "streamSid": self.stream_sid,
        })

    async def _send_json(self, message: dict):
        async with self.send_lock:
            await self.websocket.send_text(json.dumps(message, separators=(",", ":")))

    @staticmethod
    def _drain_queue(queue: asyncio.Queue):
        while True:
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                return


class RealtimeSessionManager:
    def __init__(self):
        self._sessions: dict[int, RealtimeCallSession] = {}
        self._lock = asyncio.Lock()

    async def add(self, session: RealtimeCallSession):
        async with self._lock:
            self._sessions[id(session)] = session

    async def remove(self, session: RealtimeCallSession):
        async with self._lock:
            self._sessions.pop(id(session), None)

    async def count(self) -> int:
        async with self._lock:
            return len(self._sessions)


session_manager = RealtimeSessionManager()


async def voice_stream(websocket: WebSocket):
    session = RealtimeCallSession(websocket)
    await session_manager.add(session)
    try:
        await session.run()
    finally:
        await session_manager.remove(session)
