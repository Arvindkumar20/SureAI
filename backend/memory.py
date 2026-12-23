
import sqlite3

DB_PATH = "database/chat.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_memory():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def save_message(session_id, role, content):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO chat_history (session_id, role, content)
        VALUES (?, ?, ?)
    """, (session_id, role, content))

    conn.commit()
    conn.close()


def get_history(session_id, limit=10):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT role, content, created_at
        FROM chat_history
        WHERE session_id = ?
        ORDER BY id DESC
        LIMIT ?
    """, (session_id, limit))

    rows = cursor.fetchall()
    conn.close()

    return [
        {
            "role": row[0],
            "content": row[1],
            "created_at": row[2]
        }
        for row in reversed(rows)
    ]


def get_all_sessions():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            chat.session_id,
            COALESCE(
                (
                    SELECT content
                    FROM chat_history
                    WHERE session_id = chat.session_id
                    AND role = 'user'
                    ORDER BY id ASC
                    LIMIT 1
                ),
                'New Chat'
            ) AS title,
            MAX(chat.created_at) AS updated_at,
            COUNT(*) AS total_messages

        FROM chat_history AS chat
        GROUP BY chat.session_id
        ORDER BY MAX(chat.id) DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    return [
        {
            "session_id": row[0],
            "title": row[1][:45] + ("..." if len(row[1]) > 45 else ""),
            "updated_at": row[2],
            "total_messages": row[3]
        }
        for row in rows
    ]


def delete_session(session_id: str):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM chat_history WHERE session_id = ?",
        (session_id,)
    )

    deleted_rows = cursor.rowcount
    conn.commit()
    conn.close()

    return deleted_rows > 0