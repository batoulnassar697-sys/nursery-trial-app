from pathlib import Path
import re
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
            _ctrl = re.compile(r"[\x00-\x1f\x7f]+")
            clean_sb_url = _ctrl.sub("", str(sb_url or "")).strip().rstrip("/")
            clean_sb_bucket = _ctrl.sub("", str(sb_bucket or "")).strip().strip("/")
            clean_sb_key = _ctrl.sub("", str(sb_key or "")).strip()
            clean_prefix = re.sub(r"[^A-Za-z0-9._-]+", "_", _ctrl.sub("", str(prefix or ""))).strip("_") or "media"
            raw_name = _ctrl.sub("", Path(getattr(f, "name", f"upload_{idx}")).name).strip()
            safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in raw_name) or f"upload_{idx}"
            import time, hashlib
            _h = hashlib.sha256(data).hexdigest()[:8]
            obj_name = f"{clean_prefix}_{int(time.time())}_{idx}_{_h}_{safe_name}"
            data = None
            _raw_buf = f.getbuffer() if hasattr(f, "getbuffer") else f.getvalue()
            data = bytes(_raw_buf)
            if not data:
                continue
            content_type = _ctrl.sub("", str(getattr(f, "type", None) or "application/octet-stream")).strip() or "application/octet-stream"

            if clean_sb_url and clean_sb_key and clean_sb_bucket:
                upload_url = f"{clean_sb_url}/storage/v1/object/{clean_sb_bucket}/{obj_name}"
                req = urllib.request.Request(
                    upload_url,
                    data=data,
                    method="POST",
                    headers={
                        "Authorization": f"Bearer {clean_sb_key}",
                        "apikey": clean_sb_key,
                        "Content-Type": content_type,
                        "x-upsert": "true",
                    },
                )
                try:
                    with urllib.request.urlopen(req, timeout=30) as resp:
                        if 200 <= resp.status < 300:
                            public_url = f"{clean_sb_url}/storage/v1/object/public/{clean_sb_bucket}/{obj_name}"
                            saved_paths.append(public_url)
                            continue
                except urllib.error.HTTPError as he:
                    body = he.read().decode("utf-8", errors="ignore")
                    st.warning(f"Supabase upload failed for {raw_name} ({he.code}): {body[:160]}")
                except Exception as ue:
                    st.warning(f"Supabase upload error for {raw_name}: {ue}")

            target = MEDIA_DIR / obj_name
            if data is None:
                continue
            target.write_bytes(data)
            ext = Path(safe_name).suffix.lower()
            mime_map = {
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".png": "image/png",
                ".webp": "image/webp",
                ".gif": "image/gif",
            }
            if content_type.startswith("image/") or ext in mime_map:
                import base64
                if len(data) <= 1_500_000:
                    mime = content_type if content_type.startswith("image/") else mime_map.get(ext, "image/jpeg")
                    b64 = base64.b64encode(data).decode("ascii")
                    saved_paths.append(f"data:{mime};base64,{b64}")
                else:
                    saved_paths.append(str(target))
            else:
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
        upsert_sql = """
            INSERT INTO app_state (id, payload) VALUES (1, %s)
            ON CONFLICT (id) DO UPDATE SET payload = EXCLUDED.payload
        """
        conn = None
        try:
            with _DB_LOCK:
                conn = _get_pg_conn()
                if not conn:
                    raise RuntimeError("Postgres connection is unavailable")
                try:
                    with conn.cursor() as cur:
                        cur.execute(upsert_sql, (payload,))
                    conn.commit()
                except Exception:
                    try:
                        conn.rollback()
                    except Exception:
                        pass
                    _cached_pg_conn.clear()
                    conn = _get_pg_conn()
                    if not conn:
                        raise RuntimeError("Postgres reconnect failed")
                    with conn.cursor() as cur:
                        cur.execute(upsert_sql, (payload,))
                    conn.commit()
                _cached_pg_read.clear()
            st.session_state["db_last_error"] = ""
        except Exception as exc:
            if conn is not None:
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

