import asyncio
import os
from datetime import datetime, timedelta

from dotenv import load_dotenv
from twilio.rest import Client

load_dotenv()

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
ADMIN_PHONE = os.getenv("ADMIN_PHONE", "")

_twilio_client: Client | None = None
if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN:
    _twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


def send_sms(to: str, body: str) -> bool:
    if not _twilio_client:
        print(f"[SMS] Skipped — Twilio not configured. Would send to {to}: {body}")
        return False
    try:
        _twilio_client.messages.create(
            to=to,
            from_=TWILIO_PHONE_NUMBER,
            body=body,
        )
        print(f"[SMS] Sent to {to}")
        return True
    except Exception as e:
        print(f"[SMS] Failed to {to}: {e}")
        return False


def send_meeting_confirmations(lead_phone: str, lead_name: str, date: str, time_str: str, notes: str):
    meeting_str = f"Meeting: {date}" + (f" at {time_str}" if time_str else "")
    topic = f" — {notes}" if notes else ""

    # Client SMS
    client_msg = (
        f"Namaste {lead_name or 'ji'}! "
        f"AdScale Media ki taraf se aapki meeting confirm ho gayi hai.\n"
        f"{meeting_str}{topic}.\n"
        f"Thank you! Team AdScale Media"
    )
    send_sms(lead_phone, client_msg)

    # Admin SMS
    if ADMIN_PHONE:
        admin_msg = (
            f"NEW MEETING BOOKED\n"
            f"Client: {lead_name or lead_phone}\n"
            f"Phone: {lead_phone}\n"
            f"{meeting_str}{topic}"
        )
        send_sms(ADMIN_PHONE, admin_msg)


def schedule_reminder(lead_phone: str, lead_name: str, date: str, time_str: str):
    """Schedule a reminder SMS 1 hour before the meeting."""
    try:
        dt_str = f"{date} {time_str}" if time_str else date
        for fmt in ("%Y-%m-%d %I:%M %p", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                meeting_dt = datetime.strptime(dt_str, fmt)
                break
            except ValueError:
                continue
        else:
            print(f"[REMINDER] Could not parse datetime: {dt_str}")
            return

        reminder_time = meeting_dt - timedelta(hours=1)
        now = datetime.now()
        delay = (reminder_time - now).total_seconds()

        if delay <= 0:
            print(f"[REMINDER] Meeting is within 1 hour — sending reminder now instead")
            _send_reminder(lead_phone, lead_name, date, time_str)
            return

        print(f"[REMINDER] Will remind in {delay/60:.1f} minutes")

        async def _delayed_reminder():
            await asyncio.sleep(delay)
            _send_reminder(lead_phone, lead_name, date, time_str)

        asyncio.create_task(_delayed_reminder())

    except Exception as e:
        print(f"[REMINDER] Error scheduling: {e}")


def _send_reminder(lead_phone: str, lead_name: str, date: str, time_str: str):
    # Client reminder
    client_msg = (
        f"Reminder: Aapki AdScale Media ki meeting aaj {time_str or ''} ko hai. "
        f"Kripya samay par ready rahein. Thank you!"
    )
    send_sms(lead_phone, client_msg)

    # Admin reminder
    if ADMIN_PHONE:
        admin_msg = (
            f"REMINDER: Meeting with {lead_name or lead_phone} "
            f"at {time_str or date}"
        )
        send_sms(ADMIN_PHONE, admin_msg)
