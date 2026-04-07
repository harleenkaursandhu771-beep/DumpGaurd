"""Stats counter helpers for system_stats_counter table."""

from typing import Dict, Any


STATS_DOC_PATH = ("system_stats_counter", "stats_counter")


def _stats_ref(db):
    return db.collection(STATS_DOC_PATH[0]).document(STATS_DOC_PATH[1])


def increment_stats(db, updates: Dict[str, Any]) -> None:
    """Increment numeric counters on the stats doc."""
    if not updates:
        return

    ref = _stats_ref(db)
    snap = ref.get()
    current = snap.to_dict() if snap.exists else {"counter_name": STATS_DOC_PATH[1]}
    for key, value in updates.items():
        try:
            current[key] = float(current.get(key, 0)) + float(value)
        except Exception:
            continue
    ref.set(current, merge=True)


def get_stats_counter(db):
    """Fetch raw stats counter document dict, or None when absent."""
    ref = _stats_ref(db)
    snap = ref.get()
    if not snap.exists:
        return None
    return snap.to_dict()

