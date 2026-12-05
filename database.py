import sqlite3
from config import settings

def get_db():
    conn = sqlite3.connect(settings.db_name, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    conn = sqlite3.connect(settings.db_name)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            filepath TEXT NOT NULL,
            detected_plate TEXT DEFAULT '',
            created_at TEXT DEFAULT '',
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    # Migration douce : ajoute les colonnes manquantes si la base existait déjà
    cursor.execute("PRAGMA table_info(user_images)")
    columns = [col[1] for col in cursor.fetchall()]
    if "detected_plate" not in columns:
        cursor.execute("ALTER TABLE user_images ADD COLUMN detected_plate TEXT DEFAULT ''")
    if "created_at" not in columns:
        cursor.execute("ALTER TABLE user_images ADD COLUMN created_at TEXT DEFAULT ''")

    conn.commit()
    conn.close()
