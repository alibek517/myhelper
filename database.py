import sqlite3
import datetime
import os

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "userbot.db")

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Ma'lumotlar bazasini va jadvallarni yaratish."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_states (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            state TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # Migratsiya: last_offline_reply_date ustunini qo'shish
    try:
        cursor.execute("ALTER TABLE user_states ADD COLUMN last_offline_reply_date TEXT")
    except sqlite3.OperationalError:
        # Ustun allaqachon mavjud bo'lsa, xatolikni e'tiborsiz qoldiramiz
        pass
    conn.commit()
    conn.close()

def get_user_data(user_id: int):
    """Foydalanuvchining barcha ma'lumotlarini qaytaradi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM user_states WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row

def get_user_state(user_id: int) -> str:
    """Foydalanuvchining joriy holatini qaytaradi (GREETED, NOTIFIED, MANUAL yoki None)."""
    row = get_user_data(user_id)
    if row:
        return row["state"]
    return None

def set_user_state(user_id: int, state: str, username: str = None, first_name: str = None, last_name: str = None):
    """Foydalanuvchining holatini yangilaydi yoki yangi foydalanuvchi qo'shadi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.datetime.now().isoformat()
    cursor.execute("""
        INSERT INTO user_states (user_id, username, first_name, last_name, state, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            username = COALESCE(excluded.username, user_states.username),
            first_name = COALESCE(excluded.first_name, user_states.first_name),
            last_name = COALESCE(excluded.last_name, user_states.last_name),
            state = excluded.state,
            updated_at = excluded.updated_at
    """, (user_id, username, first_name, last_name, state, now))
    conn.commit()
    conn.close()

def set_user_offline_reply_date(user_id: int, date_str: str, state: str = None, username: str = None, first_name: str = None, last_name: str = None):
    """Foydalanuvchining oxirgi oflayn xabar yuborilgan sanasini va ixtiyoriy ravishda holatini yangilaydi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    now = datetime.datetime.now().isoformat()
    
    # Agar holat ko'rsatilmagan bo'lsa va foydalanuvchi bazada bo'lmasa, MANUAL qilib qo'yamiz
    if not state:
        current_state = get_user_state(user_id)
        state = current_state if current_state else "MANUAL"

    cursor.execute("""
        INSERT INTO user_states (user_id, username, first_name, last_name, state, last_offline_reply_date, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            username = COALESCE(excluded.username, user_states.username),
            first_name = COALESCE(excluded.first_name, user_states.first_name),
            last_name = COALESCE(excluded.last_name, user_states.last_name),
            state = COALESCE(excluded.state, user_states.state),
            last_offline_reply_date = excluded.last_offline_reply_date,
            updated_at = excluded.updated_at
    """, (user_id, username, first_name, last_name, state, date_str, now))
    conn.commit()
    conn.close()

def is_excluded(user_id: int) -> bool:
    """Foydalanuvchi MANUAL holatidami (ya'ni bot unga yangi mijoz kabi javob yozmasligi kerakmi)?"""
    state = get_user_state(user_id)
    return state == "MANUAL"

