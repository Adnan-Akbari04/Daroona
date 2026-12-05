"""Persistent local conversation history using the existing PostgreSQL connection."""
from psycopg.types.json import Jsonb
from src.database import get_connection


def create_chat(title="گفتگوی جدید", medicine_id=None):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO chats (title, medicine_id) VALUES (%s, %s) RETURNING id",
                    (title[:255], medicine_id))
        return cur.fetchone()[0]


def add_message(chat_id, role, content="", image_bytes=None, sources=None):
    if role not in {"user", "assistant"}:
        raise ValueError("Invalid message role")
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("""INSERT INTO chat_messages (chat_id, role, content, image_data, sources)
                       VALUES (%s, %s, %s, %s, %s) RETURNING id""",
                    (chat_id, role, content, image_bytes, Jsonb(sources or [])))
        message_id = cur.fetchone()[0]
        cur.execute("UPDATE chats SET updated_at = NOW() WHERE id = %s", (chat_id,))
        return message_id


def get_chats(limit=50):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("""SELECT id, title, medicine_id, created_at, updated_at FROM chats
                       ORDER BY updated_at DESC, id DESC LIMIT %s""", (limit,))
        keys = ("id", "title", "medicine_id", "created_at", "updated_at")
        return [dict(zip(keys, row)) for row in cur.fetchall()]


def get_messages(chat_id):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("""SELECT id, role, content, image_data, sources, created_at
                       FROM chat_messages WHERE chat_id = %s ORDER BY id""", (chat_id,))
        return [{"id": i, "role": role, "content": content,
                 "image_bytes": bytes(image) if image is not None else None,
                 "sources": sources or [], "created_at": created}
                for i, role, content, image, sources, created in cur.fetchall()]


def get_chat(chat_id):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("""SELECT c.id, c.title, m.id, m.name_fa, m.source_url
                       FROM chats c LEFT JOIN medicines m ON m.id = c.medicine_id
                       WHERE c.id = %s""", (chat_id,))
        row = cur.fetchone()
        if row is None:
            return None
        i, title, medicine_id, name, url = row
        return {"id": i, "title": title, "medicine": None if medicine_id is None else
                {"medicine_id": medicine_id, "name": name, "source_url": url}}


def update_chat_medicine(chat_id, medicine_id, medicine_name):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("""UPDATE chats SET medicine_id = %s, title = %s, updated_at = NOW()
                       WHERE id = %s""", (medicine_id, medicine_name[:255], chat_id))


def rename_chat(chat_id, title):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE chats SET title = %s, updated_at = NOW() WHERE id = %s",
                    (title[:255], chat_id))


def delete_chat(chat_id):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM chats WHERE id = %s", (chat_id,))
