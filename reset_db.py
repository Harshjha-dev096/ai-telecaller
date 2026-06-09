from app.database.db import get_connection

def reset_leads():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM leads")
    cursor.execute("DELETE FROM sqlite_sequence WHERE name='leads'")  # resets ID auto increment

    conn.commit()
    conn.close()

    print("✅ Leads table reset successfully")

if __name__ == "__main__":
    reset_leads()