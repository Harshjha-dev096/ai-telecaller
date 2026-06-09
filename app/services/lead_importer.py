import os
import re
from datetime import datetime

import pandas as pd

from app.database.db import save_lead, get_lead_by_phone

COLUMN_MAP = {
    "client name": "customer_name",
    "name": "customer_name",
    "email": "email",
    "phone number": "phone_number",
    "phone": "phone_number",
    "contact": "phone_number",
    "mobile": "phone_number",
    "location": "location",
    "city": "location",
    "age": "age",
    "business": "business_type",
    "business type": "business_type",
    "explain your business": "business_type",
    "who are you": "business_type",
    "revenue": "revenue",
    "current monthly revenue": "revenue",
    "monthly revenue": "revenue",
    "target revenue": "target_revenue",
    "target monthly revenue": "target_revenue",
    "obstacle": "obstacles",
    "obstacles": "obstacles",
    "problem": "obstacles",
    "challenge": "obstacles",
    "facing": "obstacles",
    "social media": "social_media",
    "facebook": "social_media",
    "instagram": "social_media",
    "youtube": "social_media",
    "website": "website",
    "investment": "investment_willingness",
    "invest": "investment_willingness",
    "willing": "investment_willingness",
    "event type": "event_name",
    "event name": "event_name",
    "event date": "event_date",
    "created date": "event_date",
    "requirement": "requirement",
    "require": "requirement",
    "status": "lead_status",
    "call done": "last_call_status",
    "call status": "last_call_status",
    "comment": "conversation_summary",
    "notes": "conversation_summary",
    "delay reason": "notes",
    "reason for delay": "notes",
    "follow up": "next_follow_up_date",
    "1 to 1 call date": "next_follow_up_date",
    "call date": "next_follow_up_date",
    "budget": "budget",
    "timeline": "timeline",
}


def _normalize_header(h: str) -> str:
    return re.sub(r"[^a-z0-9\s]", "", h.strip().lower())


def _find_column(headers: list[str], *patterns: str) -> int | None:
    norm = [_normalize_header(h) for h in headers]
    for p in patterns:
        pn = _normalize_header(p)
        for i, h in enumerate(norm):
            if pn in h or h in pn:
                return i
    return None


def _match_columns(headers: list[str]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for search_key, field in COLUMN_MAP.items():
        if field in mapping:
            continue
        idx = _find_column(headers, search_key)
        if idx is not None:
            mapping[field] = idx
    return mapping


def import_excel_leads(file_path: str) -> dict:
    if not os.path.exists(file_path):
        return {"success": False, "error": f"File not found: {file_path}"}

    df = pd.read_excel(file_path)
    headers = list(df.columns)
    col_map = _match_columns(headers)

    imported = 0
    skipped = 0
    errors = []

    for idx, row in df.iterrows():
        try:
            phone_raw = str(row.iloc[col_map["phone_number"]]) if "phone_number" in col_map else ""
            phone = re.sub(r"[^0-9]", "", phone_raw)
            if not phone:
                skipped += 1
                continue
            if not phone.startswith("+"):
                phone = "+91" + phone if len(phone) == 10 else "+" + phone

            existing = get_lead_by_phone(phone)
            if existing:
                skipped += 1
                continue

            lead = {
                "phone_number": phone,
                "lead_status": "new",
                "interest_level": "cold",
                "call_attempts": 0,
                "chat_history": [],
                "lead_source": "excel-import",
            }

            for field, col_idx in col_map.items():
                if field == "phone_number":
                    continue
                val = row.iloc[col_idx]
                if pd.notna(val):
                    raw = str(val).strip()
                    # Normalize status values
                    if field == "lead_status":
                        raw = "new" if raw.lower() in ("new", "pending") else "contacted" if raw.lower() in ("contacted", "done") else raw.lower()
                    elif field == "last_call_status":
                        raw = "not_called" if raw.lower() in ("no", "not done", "") else "done"
                    lead[field] = raw

            save_lead(lead)
            imported += 1

        except Exception as e:
            errors.append(f"Row {idx + 2}: {e}")

    return {
        "success": True,
        "file": file_path,
        "total_rows": len(df),
        "imported": imported,
        "skipped": skipped,
        "errors": len(errors),
        "error_details": errors[:10],
    }
