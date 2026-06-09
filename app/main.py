import os
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, UploadFile, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from twilio.rest import Client

from app.database.db import (
    delete_lead_by_id,
    get_all_leads,
    get_lead_by_phone,
    save_lead,
    update_lead,
)
from app.database.meetings import get_all_meetings, save_meeting
from app.services.auto_dialer import dial_lead, process_new_leads

static_dir = Path(__file__).resolve().parent / "static"
from app.services.lead_importer import import_excel_leads
from app.ws.voice_stream import session_manager, voice_stream

load_dotenv()

app = FastAPI(title="AI Telecaller Realtime Voice")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Serve built frontend
frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
frontend_dist.mkdir(parents=True, exist_ok=True)
app.mount("/assets", StaticFiles(directory=str(frontend_dist / "assets")), name="frontend_assets")


@app.get("/")
async def dashboard():
    index_path = frontend_dist / "index.html"
    if index_path.exists():
        return HTMLResponse(index_path.read_text(encoding="utf-8"))
    return {"message": "Frontend not built yet — cd frontend && npm run build"}


@app.get("/api/leads")
async def api_leads():
    return get_all_leads()


def _normalize_phone(phone: str) -> str:
    phone = phone.strip().lstrip("+")
    if phone.startswith("1") or phone.startswith("91"):
        return "+" + phone
    if not phone.startswith("91"):
        return "+91" + phone
    return "+" + phone


@app.post("/api/leads")
async def api_create_lead(data: dict):
    raw_phone = data.get("phone_number", "").strip()
    if not raw_phone:
        raise HTTPException(status_code=400, detail="phone_number is required")
    phone = _normalize_phone(raw_phone)
    data["phone_number"] = phone
    existing = get_lead_by_phone(phone)
    if existing:
        call_now = data.get("call_now", False)
        call_result = None
        if call_now:
            call_result = dial_lead(phone)
        update_lead(phone, {**data, "phone_number": phone})
        return {"message": "Lead updated", "phone": phone, "call_result": call_result}
    save_lead(data)
    call_now = data.get("call_now", False)
    call_result = None
    if call_now:
        call_result = dial_lead(phone)
    return {"message": "Lead created", "phone": phone, "call_result": call_result}


@app.delete("/api/leads/{lead_id}")
async def api_delete_lead(lead_id: int):
    delete_lead_by_id(lead_id)
    return {"message": "Lead deleted", "id": lead_id}


@app.get("/api/leads/{phone}")
async def api_lead(phone: str):
    lead = get_lead_by_phone(phone)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead


@app.post("/api/upload-excel")
async def upload_excel(file: UploadFile, auto_dial: bool = False):
    ext = Path(file.filename or "leads.xlsx").suffix.lower()
    if ext not in (".xlsx", ".xls"):
        raise HTTPException(status_code=400, detail="Only .xlsx or .xls files accepted")
    dest = static_dir.parent.parent / "uploads" / file.filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    content = await file.read()
    dest.write_bytes(content)
    result = import_excel_leads(str(dest))
    if auto_dial and result.get("imported", 0) > 0:
        dial_result = process_new_leads(limit=result["imported"])
        result["auto_dial"] = dial_result
    return result


@app.post("/api/process-leads")
async def api_process_leads(limit: int = 10):
    return process_new_leads(limit=limit)


@app.get("/api/meetings")
async def api_meetings():
    return get_all_meetings()


@app.post("/api/meetings")
async def api_create_meeting(data: dict):
    return save_meeting(data)

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
BASE_URL = os.getenv("BASE_URL", "")
PUBLIC_WS_URL = os.getenv("PUBLIC_WS_URL", "").strip()
ALLOW_INSECURE_WS = os.getenv("ALLOW_INSECURE_WS", "false").lower() == "true"
APP_VERSION = "realtime-media-streams-v2"

twilio_client: Client | None = None
if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN:
    twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


def _media_stream_url() -> str:
    if PUBLIC_WS_URL:
        return PUBLIC_WS_URL.rstrip("/")

    base = BASE_URL.rstrip("/")
    parsed = urlparse(base)

    if parsed.scheme == "https":
        base = "wss://" + base[len("https://"):]
    elif parsed.scheme == "http" and ALLOW_INSECURE_WS:
        base = "ws://" + base[len("http://"):]
    elif parsed.scheme == "http":
        raise RuntimeError(
            "Twilio Media Streams requires wss://. Set BASE_URL=https://your-domain "
            "or set PUBLIC_WS_URL=wss://your-domain/ws/voice."
        )

    return f"{base}/ws/voice"


@app.get("/api/status")
def api_status():
    try:
        media_stream = _media_stream_url()
        configured = True
    except RuntimeError as exc:
        media_stream = str(exc)
        configured = False
    return {
        "message": "AI Telecaller realtime voice is running",
        "version": APP_VERSION,
        "configured": configured,
        "media_stream": media_stream,
    }


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "version": APP_VERSION,
        "active_media_streams": await session_manager.count(),
    }


@app.post("/voice")
async def voice(request: Request):
    """
    Twilio webhook — called when a call connects.
    Returns TwiML to start a bidirectional Media Stream.
    """
    form = await request.form()
    to_number = (
        form.get("To", "").strip()
        or form.get("Called", "").strip()
        or form.get("CallTo", "").strip()
        or "unknown"
    )

    try:
        stream_url = _media_stream_url()
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    response = ET.Element("Response")
    connect = ET.SubElement(response, "Connect")
    stream = ET.SubElement(connect, "Stream", {"url": stream_url})
    ET.SubElement(stream, "Parameter", {"name": "phone", "value": to_number})

    return Response(ET.tostring(response, encoding="unicode"), media_type="application/xml")


@app.post("/call-status")
async def call_status(request: Request):
    form = await request.form()
    print(f"[TWILIO] Call status update: {dict(form)}")
    return Response(status_code=200)


@app.get("/debug/twiml")
def debug_twiml(to: str = "+910000000000"):
    response = ET.Element("Response")
    connect = ET.SubElement(response, "Connect")
    stream = ET.SubElement(connect, "Stream", {"url": _media_stream_url()})
    ET.SubElement(stream, "Parameter", {"name": "phone", "value": to})
    return Response(ET.tostring(response, encoding="unicode"), media_type="application/xml")


@app.websocket("/ws/voice")
async def twilio_media_stream(websocket: WebSocket):
    await voice_stream(websocket)


@app.get("/make-call")
async def make_call(to: str = "+918004001073", from_: str | None = None):
    to = to.strip().lstrip("+")
    if not to.startswith("+"):
        to = "+" + to
    if not all([TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER]):
        raise HTTPException(status_code=500, detail="Twilio credentials are not fully configured")
    if twilio_client is None:
        raise HTTPException(status_code=500, detail="Twilio client not initialized")

    caller_id = from_ or TWILIO_PHONE_NUMBER

    try:
        call = twilio_client.calls.create(
            to=to,
            from_=caller_id,
            url=f"{BASE_URL.rstrip('/')}/voice",
            status_callback=f"{BASE_URL.rstrip('/')}/call-status",
            status_callback_event=["initiated", "ringing", "answered", "completed"],
            record=False,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Twilio API error: {exc}",
        )

    return {
        "message": "Call initiated",
        "call_sid": call.sid,
        "from": caller_id,
        "to": to,
        "status": call.status,
    }


@app.exception_handler(StarletteHTTPException)
async def spa_fallback(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404 and not request.url.path.startswith("/api/"):
        index_path = frontend_dist / "index.html"
        if index_path.exists():
            return HTMLResponse(index_path.read_text(encoding="utf-8"))
    raise exc



