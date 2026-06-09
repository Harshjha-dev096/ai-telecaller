import os

from dotenv import load_dotenv
from twilio.rest import Client

from app.database.db import get_leads_by_status, update_lead

load_dotenv()

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
BASE_URL = os.getenv("BASE_URL", "")

_twilio_client: Client | None = None
if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN:
    _twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


def _normalize_phone(phone: str) -> str:
    phone = phone.strip().lstrip("+")
    if phone.startswith("1") or phone.startswith("91"):
        return "+" + phone
    if not phone.startswith("91"):
        return "+91" + phone
    return "+" + phone


def dial_lead(phone_number: str) -> dict:
    if not _twilio_client:
        return {"success": False, "error": "Twilio not configured"}

    to = _normalize_phone(phone_number)

    try:
        call = _twilio_client.calls.create(
            to=to,
            from_=TWILIO_PHONE_NUMBER,
            url=f"{BASE_URL.rstrip('/')}/voice",
            status_callback=f"{BASE_URL.rstrip('/')}/call-status",
            status_callback_event=["initiated", "ringing", "answered", "completed"],
            record=False,
        )
        return {
            "success": True,
            "call_sid": call.sid,
            "to": to,
            "status": call.status,
        }
    except Exception as e:
        return {"success": False, "error": str(e), "to": to}


def process_new_leads(limit: int = 10, max_attempts: int = 3) -> dict:
    leads = get_leads_by_status("new", limit=limit)
    results = []

    for lead in leads:
        attempts = lead.get("call_attempts", 0) or 0
        if attempts >= max_attempts:
            continue

        phone = lead.get("phone_number", "")
        if not phone:
            continue

        result = dial_lead(phone)
        attempts += 1

        update_lead(phone, {
            "call_attempts": attempts,
            "last_call_status": result.get("status", result.get("error", "failed")),
            "lead_status": "contacted" if result["success"] else lead.get("lead_status", "new"),
        })

        results.append({
            "phone": phone,
            "name": lead.get("customer_name"),
            "success": result["success"],
            "call_sid": result.get("call_sid"),
            "status": result.get("status", result.get("error")),
        })

    return {
        "processed": len(results),
        "results": results,
    }
