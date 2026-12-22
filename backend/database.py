import os
import sqlite3
import secrets

# Always store the database file inside the backend/ folder
DB_PATH = os.path.join(os.path.dirname(__file__), "expense_splitter.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    # Return rows as dictionary-like objects (e.g., row["email"] instead of row[2])
    conn.row_factory = sqlite3.Row
    # Tell SQLite to enforce foreign key links between tables
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


INVITE_CODE_CHARS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def generate_invite_code(conn, length=6):
    """Generate a unique 6-character invite code (avoids confusing 0/O and 1/I/L)."""
    while True:
        code = "".join(secrets.choice(INVITE_CODE_CHARS) for _ in range(length))
        existing = conn.execute(
            "SELECT 1 FROM groups WHERE invite_code = ?",
            (code,)
        ).fetchone()
        if existing is None:
            return code


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 2. Groups table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            invite_code TEXT UNIQUE,
            created_by INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES users (id)
        )
    """)

    # 3. Group Members table (links users and groups)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS group_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (group_id, user_id),
            FOREIGN KEY (group_id) REFERENCES groups (id),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    # 4. Expenses table (stores each shared bill in integer paise)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            paid_by INTEGER NOT NULL,
            description TEXT NOT NULL,
            amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
            split_type TEXT NOT NULL CHECK (split_type IN ('equal', 'exact', 'percentage')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (group_id) REFERENCES groups (id),
            FOREIGN KEY (paid_by) REFERENCES users (id)
        )
    """)

    # 5. Expense Splits table (stores each member's individual share in integer paise)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expense_splits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            amount_paise INTEGER NOT NULL CHECK (amount_paise >= 0),
            UNIQUE (expense_id, user_id),
            FOREIGN KEY (expense_id) REFERENCES expenses (id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    # 6. Settlements table (records repayments between group members in integer paise)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settlements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            payer_id INTEGER NOT NULL,
            payee_id INTEGER NOT NULL,
            amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CHECK (payer_id != payee_id),
            FOREIGN KEY (group_id) REFERENCES groups (id),
            FOREIGN KEY (payer_id) REFERENCES users (id),
            FOREIGN KEY (payee_id) REFERENCES users (id)
        )
    """)

    # Migration for existing databases: add invite_code column and backfill old groups
    group_columns = [row["name"] for row in cursor.execute("PRAGMA table_info(groups)").fetchall()]
    if "invite_code" not in group_columns:
        cursor.execute("ALTER TABLE groups ADD COLUMN invite_code TEXT")

    groups_without_code = cursor.execute(
        "SELECT id FROM groups WHERE invite_code IS NULL OR invite_code = ''"
    ).fetchall()
    for row in groups_without_code:
        code = generate_invite_code(conn)
        cursor.execute(
            "UPDATE groups SET invite_code = ? WHERE id = ?",
            (code, row["id"])
        )

    cursor.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_groups_invite_code ON groups (invite_code)"
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully at:", DB_PATH)