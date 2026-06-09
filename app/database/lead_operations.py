import json
from app.database.db import get_connection


# =========================
# SAFE FIELD GETTER
# =========================
def safe_get(data, key, default=""):

    value = data.get(key, default)

    return default if value is None else value


# =========================
# SAFE JSON
# =========================
def safe_json(data):

    try:
        return json.dumps(
            data if isinstance(data, list) else []
        )

    except:
        return "[]"


def safe_load_json(data):

    try:

        if isinstance(data, list):
            return data

        if isinstance(data, str) and data:
            return json.loads(data)

        return []

    except:
        return []


# =========================
# SAVE LEAD
# =========================
def save_lead(lead_data):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO leads (

        phone_number,
        customer_name,
        business_type,
        location,

        requirement,
        budget,
        timeline,

        interest_level,
        lead_status,

        last_stage,
        conversation_summary,

        follow_up_required,
        next_follow_up_date,

        last_call_status,
        call_attempts,

        chat_history,

        email,
        age,
        revenue,
        target_revenue,
        obstacles,
        social_media,
        website,
        investment_willingness,
        event_name,
        event_date,
        lead_source

    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (

        safe_get(lead_data, "phone_number"),

        safe_get(lead_data, "customer_name"),
        safe_get(lead_data, "business_type"),
        safe_get(lead_data, "location"),

        safe_get(lead_data, "requirement"),
        safe_get(lead_data, "budget"),
        safe_get(lead_data, "timeline"),

        safe_get(lead_data, "interest_level", "cold"),
        safe_get(lead_data, "lead_status", "new"),

        safe_get(lead_data, "last_stage"),
        safe_get(lead_data, "conversation_summary"),

        int(safe_get(
            lead_data,
            "follow_up_required",
            0
        )),

        safe_get(
            lead_data,
            "next_follow_up_date"
        ),

        safe_get(
            lead_data,
            "last_call_status"
        ),

        int(safe_get(
            lead_data,
            "call_attempts",
            0
        )),

        safe_json(
            lead_data.get(
                "chat_history",
                []
            )
        ),

        safe_get(lead_data, "email"),
        safe_get(lead_data, "age"),
        safe_get(lead_data, "revenue"),
        safe_get(lead_data, "target_revenue"),
        safe_get(lead_data, "obstacles"),
        safe_get(lead_data, "social_media"),
        safe_get(lead_data, "website"),
        safe_get(lead_data, "investment_willingness"),
        safe_get(lead_data, "event_name"),
        safe_get(lead_data, "event_date"),
        safe_get(lead_data, "lead_source", "manual")
    ))

    conn.commit()
    conn.close()


# =========================
# GET LEAD
# =========================
def get_lead_by_phone(phone_number):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT * FROM leads
    WHERE phone_number = ?
    ORDER BY id DESC
    LIMIT 1
    """, (phone_number,))

    lead = cursor.fetchone()

    conn.close()

    return lead


# =========================
# UPDATE LEAD
# =========================
def update_lead(phone_number, lead_data):

    conn = get_connection()
    cursor = conn.cursor()

    existing = get_lead_by_phone(phone_number)

    if not existing:
        return save_lead(lead_data)

    existing = dict(existing)

    # =========================
    # CHAT HISTORY
    # new_chat is always the complete history
    # built by claude_service — just use it
    # =========================
    old_chat = safe_load_json(
        existing.get("chat_history")
    )

    new_chat = safe_load_json(
        lead_data.get("chat_history")
    )

    # Use new_chat when it is longer (has more turns).
    # Fall back to old_chat only if new_chat is empty.
    if new_chat and len(new_chat) >= len(old_chat):
        merged_chat = new_chat
    else:
        merged_chat = old_chat

    merged_chat = merged_chat[-20:]

    merged = {
        **existing,
        **lead_data
    }

    cursor.execute("""
    UPDATE leads SET

        customer_name = ?,
        business_type = ?,
        location = ?,

        requirement = ?,
        budget = ?,
        timeline = ?,

        interest_level = ?,
        lead_status = ?,

        last_stage = ?,
        conversation_summary = ?,

        follow_up_required = ?,
        next_follow_up_date = ?,

        last_call_status = ?,
        call_attempts = ?,

        chat_history = ?,

        email = ?,
        age = ?,
        revenue = ?,
        target_revenue = ?,
        obstacles = ?,
        social_media = ?,
        website = ?,
        investment_willingness = ?,
        event_name = ?,
        event_date = ?

    WHERE phone_number = ?
    """, (

        safe_get(merged, "customer_name"),
        safe_get(merged, "business_type"),
        safe_get(merged, "location"),

        safe_get(merged, "requirement"),
        safe_get(merged, "budget"),
        safe_get(merged, "timeline"),

        safe_get(merged, "interest_level"),
        safe_get(merged, "lead_status"),

        safe_get(merged, "last_stage"),
        safe_get(merged, "conversation_summary"),

        int(safe_get(
            merged,
            "follow_up_required",
            0
        )),

        safe_get(
            merged,
            "next_follow_up_date"
        ),

        safe_get(
            merged,
            "last_call_status"
        ),

        int(safe_get(
            merged,
            "call_attempts",
            0
        )),

        safe_json(merged_chat),

        safe_get(merged, "email"),
        safe_get(merged, "age"),
        safe_get(merged, "revenue"),
        safe_get(merged, "target_revenue"),
        safe_get(merged, "obstacles"),
        safe_get(merged, "social_media"),
        safe_get(merged, "website"),
        safe_get(merged, "investment_willingness"),
        safe_get(merged, "event_name"),
        safe_get(merged, "event_date"),

        phone_number
    ))

    conn.commit()
    conn.close()