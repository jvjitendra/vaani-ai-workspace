"""
Vaani AI Workspace — Brain Database Engine
Persistent local SQLite storage for Memories, Conversation Archives, and File Knowledge Library.
Uses SQLite FTS5 for zero-dependency, ultra-fast BM25 full-text indexing and retrieval.
"""

import os
import sqlite3
import json
import hashlib
import secrets
import base64
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent
# Store persistent database outside the actively-watched Live Server tree
is_serverless = bool(os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME") or os.environ.get("LAMBDA_TASK_ROOT"))
DEFAULT_DATA_DIR = Path("/tmp/.vaani_data") if is_serverless else Path.home() / ".vaani_data"
DATA_DIR = Path(os.environ.get("VAANI_DATA_DIR", str(DEFAULT_DATA_DIR)))
LIBRARY_DIR = DATA_DIR / "library"
DB_PATH = DATA_DIR / "vaani_brain.db"

def now_ist():
    return datetime.now(ZoneInfo("Asia/Kolkata")).isoformat()

def get_db():
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    
    # Preserve and migrate any existing database
    legacy_db = BASE_DIR / "data" / "vaani_brain.db"
    if legacy_db.exists() and not DB_PATH.exists():
        try:
            import shutil
            shutil.copy2(str(legacy_db), str(DB_PATH))
        except Exception:
            pass

    try:
        conn = sqlite3.connect(str(DB_PATH), timeout=20.0)
    except Exception:
        conn = sqlite3.connect(":memory:", timeout=20.0)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    with conn:
        # 1. Persistent Memories
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL UNIQUE,
                category TEXT DEFAULT 'general',
                source TEXT DEFAULT 'user_explicit',
                created_at TEXT,
                updated_at TEXT
            )
        """)
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                content,
                category,
                content='memories',
                content_rowid='id'
            )
        """)

        # Triggers to keep FTS in sync with memories
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
                INSERT INTO memories_fts(rowid, content, category) VALUES (new.id, new.content, new.category);
            END;
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
                INSERT INTO memories_fts(memories_fts, rowid, content, category) VALUES('delete', old.id, old.content, old.category);
            END;
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE ON memories BEGIN
                INSERT INTO memories_fts(memories_fts, rowid, content, category) VALUES('delete', old.id, old.content, old.category);
                INSERT INTO memories_fts(rowid, content, category) VALUES (new.id, new.content, new.category);
            END;
        """)

        # 2. Historical Conversations and Messages
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT,
                created_at TEXT,
                updated_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            )
        """)
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
                content,
                role,
                conversation_id UNINDEXED,
                content='messages',
                content_rowid='id'
            )
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS messages_ai AFTER INSERT ON messages BEGIN
                INSERT INTO messages_fts(rowid, content, role, conversation_id) VALUES (new.id, new.content, new.role, new.conversation_id);
            END;
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS messages_ad AFTER DELETE ON messages BEGIN
                INSERT INTO messages_fts(messages_fts, rowid, content, role, conversation_id) VALUES('delete', old.id, old.content, old.role, old.conversation_id);
            END;
        """)

        # 3. Permanent File Knowledge Library
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                filepath TEXT NOT NULL,
                file_type TEXT,
                file_size INTEGER,
                char_count INTEGER,
                chunk_count INTEGER,
                uploaded_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS doc_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                content TEXT NOT NULL,
                metadata TEXT,
                FOREIGN KEY (doc_id) REFERENCES documents(id) ON DELETE CASCADE
            )
        """)
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS doc_chunks_fts USING fts5(
                content,
                doc_id UNINDEXED,
                metadata UNINDEXED,
                content='doc_chunks',
                content_rowid='id'
            )
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS doc_chunks_ai AFTER INSERT ON doc_chunks BEGIN
                INSERT INTO doc_chunks_fts(rowid, content, doc_id, metadata) VALUES (new.id, new.content, new.doc_id, new.metadata);
            END;
        """)
        # 4. Schema Migrations (Backward Compatible)
        def ensure_column(c, tbl, col_def):
            try:
                c.execute(f"ALTER TABLE {tbl} ADD COLUMN {col_def}")
            except sqlite3.OperationalError:
                pass

        ensure_column(conn, "memories", "workspace TEXT DEFAULT 'Personal'")
        ensure_column(conn, "conversations", "workspace TEXT DEFAULT 'Personal'")
        ensure_column(conn, "documents", "workspace TEXT DEFAULT 'Personal'")

        # 5. Mission Control Task Engine
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                objective TEXT NOT NULL,
                workspace TEXT DEFAULT 'Personal',
                state TEXT DEFAULT 'Queued',
                acceptance_criteria TEXT,
                progress INTEGER DEFAULT 0,
                result TEXT,
                created_at TEXT,
                updated_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS task_steps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                step_index INTEGER NOT NULL,
                title TEXT NOT NULL,
                tool_name TEXT,
                input_data TEXT,
                output_data TEXT,
                status TEXT DEFAULT 'Pending',
                requires_approval INTEGER DEFAULT 0,
                approved INTEGER DEFAULT 0,
                error TEXT,
                created_at TEXT,
                updated_at TEXT,
                FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
            )
        """)

        # 6. Vaani Private Secure Vault
        conn.execute("""
            CREATE TABLE IF NOT EXISTS private_vault_auth (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                pin_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                created_at TEXT,
                updated_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS private_vault_items (
                id TEXT PRIMARY KEY,
                category TEXT DEFAULT 'note',
                title TEXT NOT NULL,
                content_encrypted TEXT NOT NULL,
                created_at TEXT,
                updated_at TEXT
            )
        """)

    conn.close()

# ----------------- Memory Management -----------------

def save_memory(content: str, category: str = "general", source: str = "user_explicit", workspace: str = "Personal") -> dict:
    content = content.strip()
    if not content:
        raise ValueError("Memory content cannot be empty")
    ts = now_ist()
    conn = get_db()
    with conn:
        # Check if identical exists
        cur = conn.execute("SELECT id FROM memories WHERE content = ?", (content,))
        row = cur.fetchone()
        if row:
            conn.execute("UPDATE memories SET updated_at = ?, category = ?, source = ?, workspace = ? WHERE id = ?", (ts, category, source, workspace, row["id"]))
            mem_id = row["id"]
        else:
            cur = conn.execute(
                "INSERT INTO memories (content, category, source, workspace, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (content, category, source, workspace, ts, ts)
            )
            mem_id = cur.lastrowid
    conn.close()
    return {"id": mem_id, "content": content, "category": category, "source": source, "workspace": workspace, "updated_at": ts}

def list_memories(workspace: str = None) -> list:
    conn = get_db()
    if workspace:
        cur = conn.execute("SELECT id, content, category, source, workspace, created_at, updated_at FROM memories WHERE workspace = ? ORDER BY id DESC", (workspace,))
    else:
        cur = conn.execute("SELECT id, content, category, source, workspace, created_at, updated_at FROM memories ORDER BY id DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def delete_memory(memory_id: int) -> bool:
    conn = get_db()
    with conn:
        cur = conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        deleted = cur.rowcount > 0
    conn.close()
    return deleted

def search_memories(query: str, limit: int = 5, workspace: str = None) -> list:
    query = query.strip()
    if not query:
        return list_memories(workspace=workspace)[:limit]
    conn = get_db()
    # Sanitize FTS5 query terms
    clean_q = " OR ".join([f'"{term}"' for term in query.split() if term.isalnum()])
    if not clean_q:
        clean_q = f'"{query}"'
    try:
        if workspace:
            cur = conn.execute(
                """
                SELECT m.id, m.content, m.category, m.source, m.workspace, m.created_at, m.updated_at, bm25(memories_fts) as rank
                FROM memories_fts f
                JOIN memories m ON f.rowid = m.id
                WHERE memories_fts MATCH ? AND (m.workspace = ? OR m.workspace IS NULL)
                ORDER BY rank
                LIMIT ?
                """,
                (clean_q, workspace, limit)
            )
        else:
            cur = conn.execute(
                """
                SELECT m.id, m.content, m.category, m.source, m.workspace, m.created_at, m.updated_at, bm25(memories_fts) as rank
                FROM memories_fts f
                JOIN memories m ON f.rowid = m.id
                WHERE memories_fts MATCH ?
                ORDER BY rank
                LIMIT ?
                """,
                (clean_q, limit)
            )
        rows = [dict(r) for r in cur.fetchall()]
    except Exception:
        # Fallback to LIKE
        if workspace:
            cur = conn.execute(
                "SELECT id, content, category, source, workspace, created_at, updated_at FROM memories WHERE content LIKE ? AND (workspace = ? OR workspace IS NULL) LIMIT ?",
                (f"%{query}%", workspace, limit)
            )
        else:
            cur = conn.execute(
                "SELECT id, content, category, source, workspace, created_at, updated_at FROM memories WHERE content LIKE ? LIMIT ?",
                (f"%{query}%", limit)
            )
        rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

# ----------------- Conversation History Archive -----------------

def save_chat_message(conversation_id: str, role: str, content: str, title: str = None, workspace: str = "Personal"):
    if not conversation_id or not content:
        return
    ts = now_ist()
    conn = get_db()
    with conn:
        conn.execute(
            """
            INSERT INTO conversations (id, title, workspace, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                updated_at = excluded.updated_at,
                title = COALESCE(excluded.title, conversations.title),
                workspace = COALESCE(excluded.workspace, conversations.workspace)
            """,
            (conversation_id, title or content[:50], workspace, ts, ts)
        )
        conn.execute(
            "INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (conversation_id, role, content, ts)
        )
    conn.close()

def search_history(query: str, limit: int = 5, workspace: str = None) -> list:
    query = query.strip()
    if not query:
        return []
    conn = get_db()
    clean_q = " OR ".join([f'"{term}"' for term in query.split() if term.isalnum()])
    if not clean_q:
        clean_q = f'"{query}"'
    try:
        if workspace:
            cur = conn.execute(
                """
                SELECT m.conversation_id, c.title, m.role, m.content, m.created_at, bm25(messages_fts) as rank
                FROM messages_fts f
                JOIN messages m ON f.rowid = m.id
                JOIN conversations c ON m.conversation_id = c.id
                WHERE messages_fts MATCH ? AND (c.workspace = ? OR c.workspace IS NULL)
                ORDER BY rank
                LIMIT ?
                """,
                (clean_q, workspace, limit)
            )
        else:
            cur = conn.execute(
                """
                SELECT m.conversation_id, c.title, m.role, m.content, m.created_at, bm25(messages_fts) as rank
                FROM messages_fts f
                JOIN messages m ON f.rowid = m.id
                JOIN conversations c ON m.conversation_id = c.id
                WHERE messages_fts MATCH ?
                ORDER BY rank
                LIMIT ?
                """,
                (clean_q, limit)
            )
        results = [dict(r) for r in cur.fetchall()]
    except Exception:
        if workspace:
            cur = conn.execute(
                """
                SELECT m.conversation_id, c.title, m.role, m.content, m.created_at
                FROM messages m
                JOIN conversations c ON m.conversation_id = c.id
                WHERE m.content LIKE ? AND (c.workspace = ? OR c.workspace IS NULL)
                ORDER BY m.id DESC
                LIMIT ?
                """,
                (f"%{query}%", workspace, limit)
            )
        else:
            cur = conn.execute(
                """
                SELECT m.conversation_id, c.title, m.role, m.content, m.created_at
                FROM messages m
                JOIN conversations c ON m.conversation_id = c.id
                WHERE m.content LIKE ?
                ORDER BY m.id DESC
                LIMIT ?
                """,
                (f"%{query}%", limit)
            )
        results = [dict(r) for r in cur.fetchall()]
    conn.close()
    return results

def list_conversations(limit: int = 40, workspace: str = None) -> list:
    conn = get_db()
    if workspace:
        cur = conn.execute("SELECT id, title, workspace, created_at, updated_at FROM conversations WHERE workspace = ? ORDER BY updated_at DESC LIMIT ?", (workspace, limit))
    else:
        cur = conn.execute("SELECT id, title, workspace, created_at, updated_at FROM conversations ORDER BY updated_at DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def get_conversation_messages(conversation_id: str) -> list:
    conn = get_db()
    cur = conn.execute("SELECT role, content, created_at FROM messages WHERE conversation_id = ? ORDER BY id ASC", (conversation_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

# ----------------- File Knowledge Library (RAG) -----------------

def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> list:
    """Splits long text into overlapping chunks, preserving sentence/line boundaries where possible."""
    chunks = []
    text = text.strip()
    if not text:
        return chunks
    
    start = 0
    total_len = len(text)
    while start < total_len:
        end = min(start + chunk_size, total_len)
        # Try to find paragraph break or newline
        if end < total_len:
            split_pos = text.rfind("\n", start + chunk_size // 2, end)
            if split_pos == -1:
                split_pos = text.rfind(". ", start + chunk_size // 2, end)
            if split_pos != -1:
                end = split_pos + 1
        
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= total_len:
            break
        start = max(start + 1, end - overlap)
    return chunks

def index_document(filename: str, file_bytes: bytes, file_type: str, extracted_text: str, custom_chunks: list = None) -> dict:
    """Saves document to disk, chunks content, and builds searchable FTS index."""
    doc_id = hashlib.sha256(file_bytes).hexdigest()[:16]
    stored_path = ""
    try:
        LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
        stored_path = LIBRARY_DIR / f"{doc_id}_{filename}"
        with open(stored_path, "wb") as f:
            f.write(file_bytes)
    except Exception:
        pass
        
    chunks = custom_chunks or chunk_text(extracted_text)
    ts = now_ist()
    conn = get_db()
    with conn:
        # Remove old if re-indexing
        conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        conn.execute("DELETE FROM doc_chunks WHERE doc_id = ?", (doc_id,))
        
        conn.execute(
            """
            INSERT INTO documents (id, filename, filepath, file_type, file_size, char_count, chunk_count, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (doc_id, filename, str(stored_path), file_type, len(file_bytes), len(extracted_text), len(chunks), ts)
        )
        
        for idx, chunk in enumerate(chunks, 1):
            metadata = json.dumps({"filename": filename, "chunk": idx, "total_chunks": len(chunks)})
            conn.execute(
                "INSERT INTO doc_chunks (doc_id, chunk_index, content, metadata) VALUES (?, ?, ?, ?)",
                (doc_id, idx, chunk, metadata)
            )
            
    conn.close()
    return {
        "id": doc_id,
        "filename": filename,
        "file_type": file_type,
        "size": len(file_bytes),
        "char_count": len(extracted_text),
        "chunk_count": len(chunks),
        "uploaded_at": ts
    }

def list_library_documents() -> list:
    conn = get_db()
    cur = conn.execute("SELECT id, filename, file_type, file_size, char_count, chunk_count, uploaded_at FROM documents ORDER BY uploaded_at DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def delete_library_document(doc_id: str) -> bool:
    conn = get_db()
    with conn:
        cur = conn.execute("SELECT filepath FROM documents WHERE id = ?", (doc_id,))
        row = cur.fetchone()
        if row and row["filepath"] and os.path.exists(row["filepath"]):
            try:
                os.remove(row["filepath"])
            except Exception:
                pass
        conn.execute("DELETE FROM doc_chunks WHERE doc_id = ?", (doc_id,))
        cur = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        deleted = cur.rowcount > 0
    conn.close()
    return deleted

def search_library(query: str, limit: int = 4) -> list:
    query = query.strip()
    if not query:
        return []
    conn = get_db()
    clean_q = " OR ".join([f'"{term}"' for term in query.split() if term.isalnum()])
    if not clean_q:
        clean_q = f'"{query}"'
    try:
        cur = conn.execute(
            """
            SELECT c.doc_id, d.filename, c.chunk_index, c.content, c.metadata, bm25(doc_chunks_fts) as rank
            FROM doc_chunks_fts f
            JOIN doc_chunks c ON f.rowid = c.id
            JOIN documents d ON c.doc_id = d.id
            WHERE doc_chunks_fts MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (clean_q, limit)
        )
        rows = [dict(r) for r in cur.fetchall()]
    except Exception:
        cur = conn.execute(
            """
            SELECT c.doc_id, d.filename, c.chunk_index, c.content, c.metadata
            FROM doc_chunks c
            JOIN documents d ON c.doc_id = d.id
            WHERE c.content LIKE ?
            ORDER BY c.id ASC
            LIMIT ?
            """,
            (f"%{query}%", limit)
        )
        rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

# ----------------- Mission Control Task Engine -----------------

def create_task(objective: str, acceptance_criteria: str = "", workspace: str = "Personal", steps: list = None) -> dict:
    task_id = "task_" + secrets.token_hex(6)
    ts = now_ist()
    conn = get_db()
    with conn:
        conn.execute(
            """
            INSERT INTO tasks (id, objective, workspace, state, acceptance_criteria, progress, created_at, updated_at)
            VALUES (?, ?, ?, 'Queued', ?, 0, ?, ?)
            """,
            (task_id, objective.strip(), workspace, acceptance_criteria.strip(), ts, ts)
        )
        if steps:
            for idx, st in enumerate(steps, 1):
                title = st.get("title", f"Step {idx}")
                tool_name = st.get("tool_name", "")
                input_data = json.dumps(st.get("input_data", {})) if isinstance(st.get("input_data"), (dict, list)) else str(st.get("input_data") or "")
                requires_appr = 1 if st.get("requires_approval") else 0
                conn.execute(
                    """
                    INSERT INTO task_steps (task_id, step_index, title, tool_name, input_data, status, requires_approval, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, 'Pending', ?, ?, ?)
                    """,
                    (task_id, idx, title, tool_name, input_data, requires_appr, ts, ts)
                )
    conn.close()
    return get_task(task_id)

def get_task(task_id: str) -> dict:
    conn = get_db()
    cur = conn.execute("SELECT id, objective, workspace, state, acceptance_criteria, progress, result, created_at, updated_at FROM tasks WHERE id = ?", (task_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None
    task_data = dict(row)
    cur = conn.execute(
        """
        SELECT id, step_index, title, tool_name, input_data, output_data, status, requires_approval, approved, error, created_at, updated_at
        FROM task_steps WHERE task_id = ? ORDER BY step_index ASC
        """,
        (task_id,)
    )
    task_data["steps"] = [dict(s) for s in cur.fetchall()]
    conn.close()
    return task_data

def list_tasks(workspace: str = None, limit: int = 40) -> list:
    conn = get_db()
    if workspace:
        cur = conn.execute("SELECT id, objective, workspace, state, acceptance_criteria, progress, result, created_at, updated_at FROM tasks WHERE workspace = ? ORDER BY updated_at DESC LIMIT ?", (workspace, limit))
    else:
        cur = conn.execute("SELECT id, objective, workspace, state, acceptance_criteria, progress, result, created_at, updated_at FROM tasks ORDER BY updated_at DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def update_task_state(task_id: str, state: str, progress: int = None, result: str = None) -> dict:
    valid_states = {'Queued', 'Planning', 'Running', 'Waiting for Approval', 'Paused', 'Failed', 'Cancelled', 'Completed'}
    if state not in valid_states:
        raise ValueError(f"Invalid task state: {state}")
    ts = now_ist()
    conn = get_db()
    with conn:
        if progress is not None and result is not None:
            conn.execute("UPDATE tasks SET state = ?, progress = ?, result = ?, updated_at = ? WHERE id = ?", (state, progress, result, ts, task_id))
        elif progress is not None:
            conn.execute("UPDATE tasks SET state = ?, progress = ?, updated_at = ? WHERE id = ?", (state, progress, ts, task_id))
        elif result is not None:
            conn.execute("UPDATE tasks SET state = ?, result = ?, updated_at = ? WHERE id = ?", (state, result, ts, task_id))
        else:
            conn.execute("UPDATE tasks SET state = ?, updated_at = ? WHERE id = ?", (state, ts, task_id))
    conn.close()
    return get_task(task_id)

def update_task_step(task_id: str, step_index: int, status: str = None, output_data: str = None, error: str = None, approved: bool = None) -> dict:
    ts = now_ist()
    conn = get_db()
    with conn:
        updates = ["updated_at = ?"]
        params = [ts]
        if status is not None:
            updates.append("status = ?")
            params.append(status)
        if output_data is not None:
            updates.append("output_data = ?")
            params.append(output_data)
        if error is not None:
            updates.append("error = ?")
            params.append(error)
        if approved is not None:
            updates.append("approved = ?")
            params.append(1 if approved else 0)
        params.extend([task_id, step_index])
        conn.execute(f"UPDATE task_steps SET {', '.join(updates)} WHERE task_id = ? AND step_index = ?", params)
    conn.close()
    return get_task(task_id)

def delete_task(task_id: str) -> bool:
    conn = get_db()
    with conn:
        conn.execute("DELETE FROM task_steps WHERE task_id = ?", (task_id,))
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        deleted = cur.rowcount > 0
    conn.close()
    return deleted

# ----------------- Vaani Private Secure Vault -----------------

def has_vault_pin() -> bool:
    conn = get_db()
    cur = conn.execute("SELECT id FROM private_vault_auth WHERE id = 1")
    row = cur.fetchone()
    conn.close()
    return bool(row)

def setup_vault_pin(pin: str) -> bool:
    pin = str(pin).strip()
    if len(pin) < 4:
        raise ValueError("Vault PIN must be at least 4 digits")
    salt = secrets.token_hex(16)
    pin_hash = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt.encode("utf-8"), 100000).hex()
    ts = now_ist()
    conn = get_db()
    with conn:
        conn.execute(
            """
            INSERT INTO private_vault_auth (id, pin_hash, salt, created_at, updated_at)
            VALUES (1, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                pin_hash = excluded.pin_hash,
                salt = excluded.salt,
                updated_at = excluded.updated_at
            """,
            (pin_hash, salt, ts, ts)
        )
    conn.close()
    return True

def reset_vault_pin(new_pin: str) -> bool:
    """Safely reset or re-initialize the master Vault PIN."""
    return setup_vault_pin(new_pin)

def verify_vault_pin(pin: str) -> bool:
    pin = str(pin).strip()
    conn = get_db()
    cur = conn.execute("SELECT pin_hash, salt FROM private_vault_auth WHERE id = 1")
    row = cur.fetchone()
    conn.close()
    if not row:
        return False
    expected_hash = row["pin_hash"]
    salt = row["salt"]
    test_hash = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt.encode("utf-8"), 100000).hex()
    return secrets.compare_digest(expected_hash, test_hash)

def _vault_obfuscate(text: str, key: str = "vaani_local_vault_key") -> str:
    key_bytes = key.encode("utf-8")
    text_bytes = text.encode("utf-8")
    out = bytearray(len(text_bytes))
    for i in range(len(text_bytes)):
        out[i] = text_bytes[i] ^ key_bytes[i % len(key_bytes)]
    return base64.b64encode(out).decode("utf-8")

def _vault_deobfuscate(encoded: str, key: str = "vaani_local_vault_key") -> str:
    try:
        raw = base64.b64decode(encoded.encode("utf-8"))
        key_bytes = key.encode("utf-8")
        out = bytearray(len(raw))
        for i in range(len(raw)):
            out[i] = raw[i] ^ key_bytes[i % len(key_bytes)]
        return out.decode("utf-8", errors="replace")
    except Exception:
        return encoded

def save_vault_item(title: str, content: str, category: str = "note", item_id: str = None) -> dict:
    title = title.strip()
    if not title:
        raise ValueError("Item title required")
    item_id = item_id or ("vlt_" + secrets.token_hex(6))
    encrypted = _vault_obfuscate(content)
    ts = now_ist()
    conn = get_db()
    with conn:
        conn.execute(
            """
            INSERT INTO private_vault_items (id, category, title, content_encrypted, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                content_encrypted = excluded.content_encrypted,
                category = excluded.category,
                updated_at = excluded.updated_at
            """,
            (item_id, category, title, encrypted, ts, ts)
        )
    conn.close()
    return {"id": item_id, "title": title, "category": category, "content": content, "updated_at": ts}

def list_vault_items() -> list:
    conn = get_db()
    cur = conn.execute("SELECT id, category, title, content_encrypted, created_at, updated_at FROM private_vault_items ORDER BY updated_at DESC")
    rows = []
    for r in cur.fetchall():
        d = dict(r)
        d["content"] = _vault_deobfuscate(d.pop("content_encrypted"))
        rows.append(d)
    conn.close()
    return rows

def get_vault_item(item_id: str) -> dict:
    conn = get_db()
    cur = conn.execute("SELECT id, category, title, content_encrypted, created_at, updated_at FROM private_vault_items WHERE id = ?", (item_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["content"] = _vault_deobfuscate(d.pop("content_encrypted"))
    return d

def delete_vault_item(item_id: str) -> bool:
    conn = get_db()
    with conn:
        cur = conn.execute("DELETE FROM private_vault_items WHERE id = ?", (item_id,))
        deleted = cur.rowcount > 0
    conn.close()
    return deleted

# Initialize DB on load
init_db()
