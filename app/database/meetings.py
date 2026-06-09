import sqlite3
from datetime import datetime

DATABASE_NAME = "telecaller.db"


def get_connection():
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def create_meetings_table():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS meetings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        lead_id INTEGER,
        lead_phone TEXT,
        lead_name TEXT,
        business_type TEXT,
        scheduled_date TEXT,
        scheduled_time TEXT,
        duration TEXT DEFAULT '30 min',
        meeting_type TEXT DEFAULT 'phone',
        status TEXT DEFAULT 'scheduled',
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    conn.commit()
    conn.close()


def save_meeting(data: dict) -> dict:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO meetings (
        lead_id, lead_phone, lead_name, business_type,
        scheduled_date, scheduled_time, duration,
        meeting_type, status, notes
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("lead_id"),
        data.get("lead_phone"),
        data.get("lead_name"),
        data.get("business_type"),
        data.get("scheduled_date"),
        data.get("scheduled_time"),
        data.get("duration", "30 min"),
        data.get("meeting_type", "phone"),
        data.get("status", "scheduled"),
        data.get("notes"),
    ))
    meeting_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {**data, "id": meeting_id}


def get_all_meetings():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM meetings ORDER BY scheduled_date DESC, scheduled_time DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_meeting(meeting_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def update_meeting(meeting_id: int, data: dict):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE meetings SET
        scheduled_date = ?,
        scheduled_time = ?,
        duration = ?,
        meeting_type = ?,
        status = ?,
        notes = ?
    WHERE id = ?
    """, (
        data.get("scheduled_date"),
        data.get("scheduled_time"),
        data.get("duration"),
        data.get("meeting_type"),
        data.get("status"),
        data.get("notes"),
        meeting_id,
    ))
    conn.commit()
    conn.close()


def get_meetings_by_phone(phone: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM meetings WHERE lead_phone = ? ORDER BY scheduled_date DESC", (phone,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


create_meetings_table()
