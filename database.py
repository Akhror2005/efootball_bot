import sqlite3
import os
import json

from config import DATABASE_PATH


def get_connection():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    return sqlite3.connect(
        DATABASE_PATH,
        check_same_thread=False
    )


def init_database():
    conn = get_connection()
    cursor = conn.cursor()

    # Foydalanuvchilar
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER UNIQUE NOT NULL,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pending_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_telegram_id INTEGER NOT NULL,
            payload TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Mavjud bazalarda ham bloklash ustunini yaratamiz.
    columns = {row[1] for row in cursor.execute("PRAGMA table_info(users)")}
    if "is_blocked" not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN is_blocked INTEGER NOT NULL DEFAULT 0")

    conn.commit()
    conn.close()


def is_user_blocked(telegram_id: int) -> bool:
    conn = get_connection()
    row = conn.execute(
        "SELECT is_blocked FROM users WHERE telegram_id = ?", (telegram_id,)
    ).fetchone()
    conn.close()
    return bool(row and row[0])


def get_managed_user(telegram_id: int) -> dict | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT telegram_id, username, first_name, last_name, is_blocked FROM users WHERE telegram_id = ?",
        (telegram_id,),
    ).fetchone()
    conn.close()
    return _managed_user(row) if row else None


def _managed_user(row) -> dict:
    return {
        "telegram_id": row[0], "username": row[1], "first_name": row[2],
        "last_name": row[3], "is_blocked": bool(row[4]),
    }


def list_managed_users(page: int, page_size: int = 8) -> tuple[list[dict], int]:
    conn = get_connection()
    total = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    rows = conn.execute(
        """SELECT telegram_id, username, first_name, last_name, is_blocked
           FROM users ORDER BY id DESC LIMIT ? OFFSET ?""",
        (page_size, page * page_size),
    ).fetchall()
    conn.close()
    return [_managed_user(row) for row in rows], total


def find_managed_user(query: str) -> dict | None:
    query = query.strip().lstrip("@")
    if query.isdigit():
        return get_managed_user(int(query))
    conn = get_connection()
    row = conn.execute(
        """SELECT telegram_id, username, first_name, last_name, is_blocked
           FROM users WHERE username = ? COLLATE NOCASE""",
        (query,),
    ).fetchone()
    conn.close()
    return _managed_user(row) if row else None


def set_user_blocked(telegram_id: int, blocked: bool) -> None:
    conn = get_connection()
    conn.execute("INSERT OR IGNORE INTO users (telegram_id) VALUES (?)", (telegram_id,))
    conn.execute(
        "UPDATE users SET is_blocked = ? WHERE telegram_id = ?",
        (int(blocked), telegram_id),
    )
    conn.commit()
    conn.close()


def create_pending_post(user_telegram_id: int, payload: dict) -> int:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO pending_posts (user_telegram_id, payload) VALUES (?, ?)",
        (user_telegram_id, json.dumps(payload, ensure_ascii=False))
    )
    post_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return post_id


def get_pending_post(post_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT user_telegram_id, payload, status FROM pending_posts WHERE id = ?",
        (post_id,)
    )
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "user_telegram_id": row[0],
        "payload": json.loads(row[1]),
        "status": row[2]
    }


def list_pending_posts() -> list[int]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM pending_posts WHERE status = 'pending' ORDER BY id")
    post_ids = [row[0] for row in cursor.fetchall()]
    conn.close()
    return post_ids


def list_user_posts(user_telegram_id: int, limit: int = 10) -> list[dict]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """SELECT id, payload, status, created_at
           FROM pending_posts
           WHERE user_telegram_id = ?
           ORDER BY id DESC
           LIMIT ?""",
        (user_telegram_id, limit)
    )
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "id": row[0],
            "payload": json.loads(row[1]),
            "status": row[2],
            "created_at": row[3],
        }
        for row in rows
    ]


def get_user_post(user_telegram_id: int, post_id: int) -> dict | None:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """SELECT id, payload, status, created_at
           FROM pending_posts
           WHERE user_telegram_id = ? AND id = ?""",
        (user_telegram_id, post_id)
    )
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "id": row[0],
        "payload": json.loads(row[1]),
        "status": row[2],
        "created_at": row[3],
    }


def update_pending_post_status(post_id: int, status: str, expected: str = "pending") -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE pending_posts SET status = ? WHERE id = ? AND status = ?",
        (status, post_id, expected)
    )
    updated = cursor.rowcount == 1
    conn.commit()
    conn.close()
    return updated


def update_pending_post_payload(post_id: int, payload: dict) -> None:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE pending_posts SET payload = ? WHERE id = ?",
        (json.dumps(payload, ensure_ascii=False), post_id)
    )
    conn.commit()
    conn.close()


def add_user(
    telegram_id: int,
    username: str | None,
    first_name: str | None,
    last_name: str | None
):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO users (
            telegram_id,
            username,
            first_name,
            last_name
        )
        VALUES (?, ?, ?, ?)
    """, (
        telegram_id,
        username,
        first_name,
        last_name
    ))

    # Agar foydalanuvchi oldin mavjud bo'lsa,
    # username/name ma'lumotlarini yangilaymiz.
    cursor.execute("""
        UPDATE users
        SET
            username = ?,
            first_name = ?,
            last_name = ?
        WHERE telegram_id = ?
    """, (
        username,
        first_name,
        last_name,
        telegram_id
    ))

    conn.commit()
    conn.close()
