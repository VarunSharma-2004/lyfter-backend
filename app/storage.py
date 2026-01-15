import sqlite3
from datetime import datetime
from urllib.parse import urlparse
from app.config import DATABASE_URL

def get_db_path():
    return DATABASE_URL.replace("sqlite:///", "")

DB_PATH = get_db_path()

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            message_id TEXT PRIMARY KEY,
            from_msisdn TEXT NOT NULL,
            to_msisdn TEXT NOT NULL,
            ts TEXT NOT NULL,
            text TEXT,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def insert_message(msg):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO messages
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            msg.message_id,
            msg.from_msisdn,
            msg.to_msisdn,
            msg.ts,
            msg.text,
            datetime.utcnow().isoformat() + "Z"
        ))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def list_messages(limit=50, offset=0, from_filter=None, since=None, q=None):
    conn = get_connection()
    cursor = conn.cursor()

    query = "SELECT message_id, from_msisdn, to_msisdn, ts, text FROM messages WHERE 1=1"
    params = []

    if from_filter:
        query += " AND from_msisdn = ?"
        params.append(from_filter)

    if since:
        query += " AND ts >= ?"
        params.append(since)

    if q:
        query += " AND text LIKE ?"
        params.append(f"%{q}%")

    count_query = "SELECT COUNT(*) FROM (" + query + ")"
    cursor.execute(count_query, params)
    total = cursor.fetchone()[0]

    query += " ORDER BY ts ASC, message_id ASC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor.execute(query, params)
    rows = cursor.fetchall()

    conn.close()

    data = []
    for r in rows:
        data.append({
            "message_id": r[0],
            "from": r[1],
            "to": r[2],
            "ts": r[3],
            "text": r[4]
        })

    return data, total

def get_stats():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM messages")
    total_messages = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(DISTINCT from_msisdn) FROM messages")
    senders_count = cursor.fetchone()[0]

    cursor.execute("""
        SELECT from_msisdn, COUNT(*) as cnt
        FROM messages
        GROUP BY from_msisdn
        ORDER BY cnt DESC
        LIMIT 10
    """)
    rows = cursor.fetchall()

    messages_per_sender = []
    for r in rows:
        messages_per_sender.append({
            "from": r[0],
            "count": r[1]
        })

    cursor.execute("SELECT MIN(ts), MAX(ts) FROM messages")
    row = cursor.fetchone()
    first_ts = row[0]
    last_ts = row[1]

    conn.close()

    return {
        "total_messages": total_messages,
        "senders_count": senders_count,
        "messages_per_sender": messages_per_sender,
        "first_message_ts": first_ts,
        "last_message_ts": last_ts
    }