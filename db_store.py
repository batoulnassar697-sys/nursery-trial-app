from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
import pathlib, tempfile
import hashlib, json, os, sqlite3, time, zlib
from pathlib import Path
import streamlit as st
MEDIA_DIR = Path(__file__).resolve().parent / "uploaded_media"
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

import urllib.request
import urllib.error

def _get_secret(name: str) -> str:
    try:
        if name in st.secrets:
            return str(st.secrets[name]).strip()
    except Exception:
        pass
    return os.environ.get(name, "").strip()

def Save_uploads(files, prefix):
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    saved_paths = []
    sb_url = _get_secret("SUPABASE_URL").rstrip("/")
    sb_key = _get_secret("SUPABASE_SERVICE_KEY")
    sb_bucket = _get_secret("SUPABASE_MEDIA_BUCKET") or "nursery-media"

    for idx, f in enumerate(files or []):
        try:
            raw_name = Path(getattr(f, "name", f"upload_{idx}")).name
            safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in raw_name) or f"upload_{idx}"
            obj_name = f"{prefix}_{idx}_{safe_name}"
            data = bytes(f.getbuffer() if hasattr(f, "getbuffer") else f.getvalue())

            if sb_url and sb_key:
                upload_url = f"{sb_url}/storage/v1/object/{sb_bucket}/{obj_name}"
                req = urllib.request.Request(
                    upload_url,
                    data=data,
                    method="POST",
                    headers={
                        "Authorization": f"Bearer {sb_key}",
                        "apikey": sb_key,
                        "Content-Type": getattr(f, "type", None) or "application/octet-stream",
                        "x-upsert": "true",
                    },
                )
                try:
                    with urllib.request.urlopen(req, timeout=30) as resp:
                        if 200 <= resp.status < 300:
                            public_url = f"{sb_url}/storage/v1/object/public/{sb_bucket}/{obj_name}"
                            saved_paths.append(public_url)
                            continue
                except urllib.error.HTTPError as he:
                    body = he.read().decode("utf-8", errors="ignore")
                    st.warning(f"Supabase upload failed for {raw_name} ({he.code}): {body[:160]}")
                except Exception as ue:
                    st.warning(f"Supabase upload error for {raw_name}: {ue}")

            target = MEDIA_DIR / obj_name
            target.write_bytes(data)
            saved_paths.append(str(target))
        except Exception as e:
            try:
                st.warning(f"Upload failed for {getattr(f, 'name', idx)}: {e}")
            except Exception:
                pass
    return saved_paths
import os
import sqlite3

DATA_FILE = BASE_DIR / "data.json"
_FALLBACK_DB = pathlib.Path(tempfile.gettempdir()) / "nursery_data.json"
DB_FILE = BASE_DIR / "nursery.db"

def _get_pg_url():
    try:
        if "DATABASE_URL" in st.secrets:
            return str(st.secrets["DATABASE_URL"]).strip()
    except Exception:
        pass
    return os.environ.get("DATABASE_URL", "").strip()

@st.cache_resource
def _cached_pg_conn(url: str):
    import psycopg2
    if "sslmode=" not in url:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}sslmode=require"
    conn = psycopg2.connect(url, connect_timeout=8)
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS app_state (
                id INTEGER PRIMARY KEY,
                payload TEXT NOT NULL
            )
        """)
    conn.commit()
    return conn

import threading
_DB_LOCK = threading.Lock()

def _get_pg_conn():
    url = _get_pg_url()
    if not url:
        return None
    conn = _cached_pg_conn(url)
    try:
        if conn.closed != 0:
            _cached_pg_conn.clear()
            conn = _cached_pg_conn(url)
        else:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
            conn.commit()
    except Exception:
        _cached_pg_conn.clear()
        conn = _cached_pg_conn(url)
    return conn

@st.cache_resource
def _get_sqlite_conn():
    conn = sqlite3.connect(str(DB_FILE), check_same_thread=False, timeout=15.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS app_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            payload TEXT NOT NULL
        )
    """)
    conn.commit()
    return conn

@st.cache_data(ttl=5, show_spinner=False)
def _cached_pg_read() -> str:
    conn = _get_pg_conn()
    if not conn:
        return ""
    with conn.cursor() as cur:
        cur.execute("SELECT payload FROM app_state WHERE id = 1")
        row = cur.fetchone()
    conn.commit()
    return row[0] if (row and row[0]) else ""

def Load_db():
    st.session_state.setdefault("db_last_error", "")
    if _get_pg_url():
        try:
            raw = _cached_pg_read()
            if raw:
                data = json.loads(raw)
                if isinstance(data, dict):
                    st.session_state["db_last_error"] = ""
                    return data
        except Exception as exc:
            _cached_pg_read.clear()
            st.session_state["db_last_error"] = f"PG Load error: {exc}"
            try:
                st.error(f"Database load error: {exc}")
            except Exception:
                pass

    try:
        conn = _get_sqlite_conn()
        row = conn.execute("SELECT payload FROM app_state WHERE id = 1").fetchone()
        if row and row[0]:
            data = json.loads(row[0])
            if isinstance(data, dict):
                return data
    except Exception:
        pass

    for candidate in (DATA_FILE, _FALLBACK_DB):
        if candidate.exists():
            try:
                data = json.loads(candidate.read_text(encoding="utf-8"))
                if isinstance(data, dict) and data:
                    return data
            except Exception:
                continue
    return {}

def Save_db(db):
    payload = json.dumps(db, ensure_ascii=False, separators=(",", ":"))
    st.session_state.setdefault("db_last_error", "")

    if _get_pg_url():
        try:
            conn = _get_pg_conn()
            if conn:
                try:
                    with conn.cursor() as cur:
                        cur.execute("SELECT id FROM app_state WHERE id = 1 FOR UPDATE")
                        cur.execute("""
                            INSERT INTO app_state (id, payload) VALUES (1, %s)
                            ON CONFLICT (id) DO UPDATE SET payload = EXCLUDED.payload
                        """, (payload,))
                    conn.commit()
                except Exception:
                    with _DB_LOCK:
                        _cached_pg_conn.clear()
                    conn = _get_pg_conn()
                    with conn.cursor() as cur:
                        cur.execute("SELECT id FROM app_state WHERE id = 1 FOR UPDATE")
                        cur.execute("""
                            INSERT INTO app_state (id, payload) VALUES (1, %s)
                            ON CONFLICT (id) DO UPDATE SET payload = EXCLUDED.payload
                        """, (payload,))
                    conn.commit()
                _cached_pg_read.clear()
                st.session_state["db_last_error"] = ""
        except Exception as exc:
            try:
                conn.rollback()
            except Exception:
                pass
            with _DB_LOCK:
                _cached_pg_conn.clear()
                _cached_pg_read.clear()
            st.session_state["db_last_error"] = f"PG Save error: {exc}"
            try:
                st.error(f"Database save error (changes were NOT saved to cloud): {exc}")
            except Exception:
                pass

    try:
        conn = _get_sqlite_conn()
        conn.execute("""
            INSERT INTO app_state (id, payload) VALUES (1, ?)
            ON CONFLICT(id) DO UPDATE SET payload = excluded.payload
        """, (payload,))
        conn.commit()
    except Exception:
        pass

    for target in (DATA_FILE, _FALLBACK_DB):
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            import os, tempfile
            fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), prefix=".tmp_", suffix=".json")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(payload)
                os.replace(tmp_name, target)
            except Exception:
                try: os.unlink(tmp_name)
                except Exception: pass
                raise
        except Exception:
            continue

