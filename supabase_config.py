"""
Supabase REST configuration and lightweight data access wrappers.
"""

import os
from typing import Any, Dict, List, Optional

import requests
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError("SUPABASE_URL and SUPABASE_KEY must be set in .env")

DEMO_MODE = True

# Supabase Auth endpoints use a different base URL path than PostgREST.
SUPABASE_AUTH_URL = os.getenv("SUPABASE_AUTH_URL", f"{SUPABASE_URL}/auth/v1").rstrip("/")

# Lightweight connectivity check (never crashes app)
try:
    _ping = (
        requests.get(
            f"{SUPABASE_URL}/rest/v1/system_stats_counter",
            headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"},
            params={"select": "id", "limit": "1"},
            timeout=10,
        )
    )
    _ping.raise_for_status()
    print("Supabase connected.")
except Exception as _e:
    # Keep logs ASCII-only (Windows consoles can be cp1252).
    print(f"Supabase connection check failed (continuing): {_e}")


def supabase_auth_signup(email: str, password: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Sign up via Supabase Auth (email/password).
    Returns Supabase JSON response (may or may not include session depending on email confirmation settings).
    """
    payload: Dict[str, Any] = {"email": email, "password": password}
    if data:
        payload["data"] = data
    resp = requests.post(
        f"{SUPABASE_AUTH_URL}/signup",
        headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", "Content-Type": "application/json"},
        json=payload,
        timeout=30,
    )
    # Supabase uses 4xx with JSON error bodies
    try:
        body = resp.json()
    except Exception:
        body = {"error": resp.text}
    if not resp.ok:
        raise RuntimeError(body.get("msg") or body.get("error_description") or body.get("error") or "Signup failed")
    return body


def supabase_auth_login(email: str, password: str) -> Dict[str, Any]:
    """Password grant login. Returns JSON containing access_token/refresh_token/user."""
    resp = requests.post(
        f"{SUPABASE_AUTH_URL}/token",
        params={"grant_type": "password"},
        headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", "Content-Type": "application/json"},
        json={"email": email, "password": password},
        timeout=30,
    )
    try:
        body = resp.json()
    except Exception:
        body = {"error": resp.text}
    if not resp.ok:
        raise RuntimeError(body.get("error_description") or body.get("msg") or body.get("error") or "Login failed")
    return body


def supabase_auth_get_user(access_token: str) -> Dict[str, Any]:
    """Validate an access_token and return the user JSON."""
    resp = requests.get(
        f"{SUPABASE_AUTH_URL}/user",
        headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {access_token}"},
        timeout=30,
    )
    try:
        body = resp.json()
    except Exception:
        body = {"error": resp.text}
    if not resp.ok:
        raise RuntimeError(body.get("error_description") or body.get("msg") or body.get("error") or "Unauthorized")
    return body


class _SimpleResponse:
    def __init__(self, data):
        self.data = data


class SupabaseTableQuery:
    def __init__(self, table_name: str):
        self.table_name = table_name
        self.filters: List[tuple] = []
        self.order_by_field: Optional[str] = None
        self.order_desc = False
        self.limit_n: Optional[int] = None
        self.payload: Optional[Dict[str, Any]] = None
        self.mode = "select"
        self.on_conflict_field: Optional[str] = None

    def select(self, _cols: str):
        self.mode = "select"
        return self

    def insert(self, payload: Dict[str, Any]):
        self.mode = "insert"
        self.payload = payload
        return self

    def upsert(self, payload: Dict[str, Any], on_conflict: Optional[str] = None):
        self.mode = "upsert"
        self.payload = payload
        self.on_conflict_field = on_conflict
        return self

    def update(self, payload: Dict[str, Any]):
        self.mode = "update"
        self.payload = payload
        return self

    def eq(self, field: str, value: Any):
        self.filters.append((field, "eq", value))
        return self

    def gte(self, field: str, value: Any):
        self.filters.append((field, "gte", value))
        return self

    def lte(self, field: str, value: Any):
        self.filters.append((field, "lte", value))
        return self

    def order(self, field: str, desc: bool = False):
        self.order_by_field = field
        self.order_desc = desc
        return self

    def limit(self, n: int):
        self.limit_n = n
        return self

    def execute(self):
        headers = {
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }
        url = f"{SUPABASE_URL}/rest/v1/{self.table_name}"
        params: Dict[str, str] = {}

        for field, op, value in self.filters:
            params[field] = f"{op}.{value}"
        if self.mode == "upsert" and self.on_conflict_field:
            params["on_conflict"] = self.on_conflict_field
        if self.order_by_field:
            params["order"] = f"{self.order_by_field}.{'desc' if self.order_desc else 'asc'}"
        if self.limit_n is not None:
            params["limit"] = str(self.limit_n)

        if self.mode == "select":
            params["select"] = "*"
            resp = requests.get(url, headers=headers, params=params, timeout=30)
        elif self.mode == "insert":
            resp = requests.post(url, headers=headers, params=params, json=self.payload, timeout=30)
        elif self.mode == "upsert":
            headers["Prefer"] = "resolution=merge-duplicates,return=representation"
            resp = requests.post(url, headers=headers, params=params, json=self.payload, timeout=30)
        elif self.mode == "update":
            resp = requests.patch(url, headers=headers, params=params, json=self.payload, timeout=30)
        else:
            raise RuntimeError("Unsupported query mode")

        resp.raise_for_status()
        data = resp.json() if resp.text else []
        return _SimpleResponse(data if isinstance(data, list) else [data])


class SupabaseClient:
    def table(self, table_name: str):
        return SupabaseTableQuery(table_name)


supabase = SupabaseClient()


class DocSnapshot:
    def __init__(self, data: Optional[Dict[str, Any]], doc_id: str):
        self._data = data
        self.id = doc_id
        self.exists = data is not None

    def to_dict(self):
        return self._data


def _doc_key_field(table_name: str) -> Optional[str]:
    mapping = {
        "dumps": "dump_id",
        "contractors": "contractor_id",
        "permits": "permit_id",
        "violations": "violation_id",
        "citizen_reports": "report_id",
        "facilities": "facility_id",
        "disposal_receipts": "receipt_id",
        "alerts": "alert_id",
        "truck_sightings": "sighting_id",
        "registered_trucks": "truck_id",
        "bookings": "booking_id",
        "system_stats_counter": "counter_name",
        "_seed_markers": "marker_name",
    }
    return mapping.get(table_name)


class QueryRef:
    def __init__(self, table_name: str):
        self.table_name = table_name
        self._filters: List[tuple] = []
        self._order_field: Optional[str] = None
        self._order_desc: bool = False
        self._limit: Optional[int] = None
        self._start_after_id: Optional[str] = None

    def where(self, field: str, op: str, value: Any):
        self._filters.append((field, op, value))
        return self

    def order_by(self, field: str, direction=None):
        self._order_field = field
        self._order_desc = "desc" in str(direction).lower()
        return self

    def limit(self, n: int):
        self._limit = n
        return self

    def start_after(self, doc_snapshot: DocSnapshot):
        self._start_after_id = doc_snapshot.id
        return self

    def stream(self):
        query = supabase.table(self.table_name).select("*")
        for field, op, value in self._filters:
            if op == "==":
                query = query.eq(field, value)
            elif op == ">=":
                query = query.gte(field, value)
            elif op == "<=":
                query = query.lte(field, value)
            else:
                query = query.eq(field, value)
        if self._order_field:
            query = query.order(self._order_field, desc=self._order_desc)
        if self._limit:
            query = query.limit(self._limit)
        rows = query.execute().data or []

        if self._start_after_id:
            idx = -1
            for i, row in enumerate(rows):
                key_field = _doc_key_field(self.table_name) or "id"
                if row.get(key_field) == self._start_after_id:
                    idx = i
                    break
            if idx >= 0:
                rows = rows[idx + 1 :]
        key_field = _doc_key_field(self.table_name) or "id"
        return iter([DocSnapshot(r, str(r.get(key_field, r.get("id", "")))) for r in rows])


class DocumentRef:
    def __init__(self, table_name: str, doc_id: str):
        self.table_name = table_name
        self.doc_id = doc_id

    def set(self, data: Dict[str, Any], merge: bool = False):
        payload = dict(data or {})
        key_field = _doc_key_field(self.table_name)
        if key_field and key_field not in payload:
            payload[key_field] = self.doc_id
        supabase.table(self.table_name).upsert(payload, on_conflict=key_field).execute()

    def get(self):
        key_field = _doc_key_field(self.table_name) or "id"
        res = supabase.table(self.table_name).select("*").eq(key_field, self.doc_id).limit(1).execute()
        rows = res.data or []
        row = rows[0] if rows else None
        return DocSnapshot(row, self.doc_id)

    def update(self, updates: Dict[str, Any]):
        key_field = _doc_key_field(self.table_name) or "id"
        supabase.table(self.table_name).update(dict(updates or {})).eq(key_field, self.doc_id).execute()


class CollectionRef(QueryRef):
    def __init__(self, table_name: str):
        super().__init__(table_name)

    def document(self, doc_id: str):
        return DocumentRef(self.table_name, doc_id)


class DBClient:
    def collection(self, table_name: str):
        return CollectionRef(table_name)


db = DBClient()


class LocalBlob:
    def __init__(self, path: str):
        self.path = path.replace("\\", "/").lstrip("/")
        self.public_url = f"/uploads/{self.path}"

    def upload_from_string(self, data, content_type=""):
        self._save(data)

    def upload_from_file(self, file_obj, content_type=""):
        self._save(file_obj.read())

    def make_public(self):
        return None

    def _save(self, data):
        full_path = os.path.join("uploads", self.path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        payload = data if isinstance(data, bytes) else str(data).encode("utf-8")
        with open(full_path, "wb") as f:
            f.write(payload)


class LocalBucket:
    def blob(self, path: str):
        return LocalBlob(path)


bucket = LocalBucket()

