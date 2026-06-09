import sqlite3
import json

from datetime import datetime

DATABASE_NAME = "telecaller.db"

# =========================
# CONNECTION
# =========================
def get_connection():

    conn = sqlite3.connect(DATABASE_NAME)

    conn.row_factory = sqlite3.Row

    return conn

# =========================
# SAFE JSON
# =========================
def safe_json(data):

    try:
        return json.dumps(data)

    except:
        return "[]"

# =========================
# ROW TO DICT
# =========================
def row_to_dict(row):

    if not row:
        return None

    return dict(row)

# =========================
# CREATE TABLE
# =========================
def create_leads_table():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS leads (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        phone_number TEXT UNIQUE,

        customer_name TEXT,
        business_type TEXT,
        location TEXT,

        requirement TEXT,
        budget TEXT,
        timeline TEXT,

        interest_level TEXT DEFAULT 'cold',
        lead_status TEXT DEFAULT 'new',

        last_stage TEXT,
        conversation_summary TEXT,

        follow_up_required INTEGER DEFAULT 0,
        next_follow_up_date TEXT,

        last_call_status TEXT,

        call_attempts INTEGER DEFAULT 0,

        chat_history TEXT DEFAULT '[]',

        -- Campaign lead fields
        email TEXT,
        age TEXT,
        revenue TEXT,
        target_revenue TEXT,
        obstacles TEXT,
        social_media TEXT,
        website TEXT,
        investment_willingness TEXT,
        event_name TEXT,
        event_date TEXT,
        lead_source TEXT DEFAULT 'excel-import',

        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_phone
    ON leads(phone_number)
    """)

    conn.commit()
    conn.close()

# =========================
# GET LEAD
# =========================
def get_lead_by_phone(phone_number):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT * FROM leads
        WHERE phone_number = ?
        """,
        (phone_number,)
    )

    row = cursor.fetchone()

    conn.close()

    return row_to_dict(row)

# =========================
# SAVE LEAD
# =========================
def save_lead(data):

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
        lead_source,

        created_at,
        updated_at

    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (

        data.get("phone_number"),

        data.get("customer_name"),
        data.get("business_type"),
        data.get("location"),

        data.get("requirement"),
        data.get("budget"),
        data.get("timeline"),

        data.get("interest_level", "cold"),
        data.get("lead_status", "new"),

        data.get("last_stage"),
        data.get("conversation_summary"),

        data.get("follow_up_required", 0),
        data.get("next_follow_up_date"),

        data.get("last_call_status"),
        data.get("call_attempts", 0),

        safe_json(
            data.get("chat_history", [])
        ),

        data.get("email"),
        data.get("age"),
        data.get("revenue"),
        data.get("target_revenue"),
        data.get("obstacles"),
        data.get("social_media"),
        data.get("website"),
        data.get("investment_willingness"),
        data.get("event_name"),
        data.get("event_date"),
        data.get("lead_source", "excel-import"),

        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()

# =========================
# UPDATE LEAD
# =========================
def update_lead(phone_number, data):

    conn = get_connection()
    cursor = conn.cursor()

    updated_time = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    cursor.execute("""
    UPDATE leads SET

        phone_number = ?,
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
        event_date = ?,

        updated_at = ?

    WHERE phone_number = ?
    """, (

        data.get("phone_number", phone_number),
        data.get("customer_name"),
        data.get("business_type"),
        data.get("location"),

        data.get("requirement"),
        data.get("budget"),
        data.get("timeline"),

        data.get("interest_level", "cold"),
        data.get("lead_status", "active"),

        data.get("last_stage"),
        data.get("conversation_summary"),

        data.get("follow_up_required", 0),
        data.get("next_follow_up_date"),

        data.get("last_call_status"),
        data.get("call_attempts", 0),

        safe_json(
            data.get("chat_history", [])
        ),

        data.get("email"),
        data.get("age"),
        data.get("revenue"),
        data.get("target_revenue"),
        data.get("obstacles"),
        data.get("social_media"),
        data.get("website"),
        data.get("investment_willingness"),
        data.get("event_name"),
        data.get("event_date"),

        updated_time,

        phone_number
    ))

    conn.commit()
    conn.close()

# =========================
# DELETE LEAD
# =========================
def delete_lead(phone_number):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        DELETE FROM leads
        WHERE phone_number = ?
        """,
        (phone_number,)
    )

    conn.commit()
    conn.close()

# =========================
# DELETE LEAD BY ID
# =========================
def delete_lead_by_id(lead_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM leads WHERE id = ?", (lead_id,))
    conn.commit()
    conn.close()


# =========================
# GET ALL LEADS
# =========================
def get_all_leads():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT * FROM leads
    ORDER BY updated_at DESC
    """)

    rows = cursor.fetchall()

    conn.close()

    return [dict(row) for row in rows]

# =========================
# GET LEADS BY STATUS
# =========================
def get_leads_by_status(status: str, limit: int = 50):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT * FROM leads
    WHERE LOWER(lead_status) = LOWER(?)
    ORDER BY created_at ASC
    LIMIT ?
    """, (status, limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# =========================
# AUTO CREATE TABLE
# =========================
create_leads_table()