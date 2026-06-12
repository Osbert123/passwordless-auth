import sqlite3
import json

DB_NAME = "passwordless.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Credentials table (stores WebAuthn public keys)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS credentials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            credential_id BLOB UNIQUE NOT NULL,
            public_key BLOB NOT NULL,
            sign_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    conn.commit()
    conn.close()
    print("Database initialized successfully!")

def create_user(username):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username) VALUES (?)", (username,))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None  # Username already exists
    finally:
        conn.close()

def get_user_by_username(username):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()
    return user

def get_user_by_id(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return user

def save_credential(user_id, credential_id, public_key, sign_count):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO credentials (user_id, credential_id, public_key, sign_count)
        VALUES (?, ?, ?, ?)
    ''', (user_id, credential_id, public_key, sign_count))
    conn.commit()
    conn.close()

def get_credential(credential_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM credentials WHERE credential_id = ?", (credential_id,))
    credential = cursor.fetchone()
    conn.close()
    return credential

def get_credentials_by_user(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM credentials WHERE user_id = ?", (user_id,))
    credentials = cursor.fetchall()
    conn.close()
    return credentials

def update_sign_count(credential_id, new_count):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE credentials SET sign_count = ? WHERE credential_id = ?
    ''', (new_count, credential_id))
    conn.commit()
    conn.close()

