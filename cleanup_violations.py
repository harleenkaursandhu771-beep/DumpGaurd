"""
Cleanup script: Deletes ALL violations from Supabase and re-seeds 3 clean ones 
with realistic penalty amounts.
"""
import os
import sys
import uuid
import requests
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

headers = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation",
}

# Step 1: Get all violations
print("Fetching all violations...")
r = requests.get(
    f"{SUPABASE_URL}/rest/v1/violations",
    headers=headers,
    params={"select": "violation_id,penalty_amount"},
    timeout=30,
)
data = r.json()
print(f"Found {len(data)} violations, total penalties: {sum(v.get('penalty_amount', 0) for v in data)}")

# Step 2: Delete ALL violations
print("\nDeleting all violations...")
del_resp = requests.delete(
    f"{SUPABASE_URL}/rest/v1/violations",
    headers=headers,
    params={"violation_id": "neq.NONE_MATCH_PLACEHOLDER"},  # matches all
    timeout=30,
)
print(f"Delete status: {del_resp.status_code}")

# Step 3: Re-seed 3 clean violations with realistic penalties
print("\nRe-seeding 3 clean violations...")
clean_violations = [
    {
        "violation_id": str(uuid.uuid4()),
        "contractor_id": "contractor-001",
        "dump_id": "",
        "permit_id": "",
        "violation_type": "disposal_weight_mismatch",
        "penalty_amount": 10000,
        "notice_pdf_url": "",
        "issued_at": "2026-03-12T10:00:00",
        "status": "issued",
    },
    {
        "violation_id": str(uuid.uuid4()),
        "contractor_id": "contractor-003",
        "dump_id": "",
        "permit_id": "",
        "violation_type": "illegal_dumping",
        "penalty_amount": 50000,
        "notice_pdf_url": "",
        "issued_at": "2026-03-20T15:30:00",
        "status": "disputed",
    },
    {
        "violation_id": str(uuid.uuid4()),
        "contractor_id": "contractor-003",
        "dump_id": "",
        "permit_id": "",
        "violation_type": "disposal_weight_mismatch",
        "penalty_amount": 10000,
        "notice_pdf_url": "",
        "issued_at": "2026-03-28T09:00:00",
        "status": "paid",
    },
]

for v in clean_violations:
    r = requests.post(
        f"{SUPABASE_URL}/rest/v1/violations",
        headers=headers,
        json=v,
        timeout=30,
    )
    status = "OK" if r.ok else f"FAIL({r.status_code})"
    print(f"  {v['violation_type']} - Rs.{v['penalty_amount']:,} ({v['status']}) -> {status}")

# Step 4: Update stats counter
print("\nUpdating stats counter...")
total_penalty = sum(v["penalty_amount"] for v in clean_violations)
stats_update = {
    "counter_name": "stats_counter",
    "violations.total": len(clean_violations),
    "violations.total_penalties": total_penalty,
    "violations.paid": sum(1 for v in clean_violations if v["status"] == "paid"),
}
r = requests.post(
    f"{SUPABASE_URL}/rest/v1/system_stats_counter",
    headers={**headers, "Prefer": "resolution=merge-duplicates,return=representation"},
    params={"on_conflict": "counter_name"},
    json=stats_update,
    timeout=30,
)
print(f"Stats update status: {r.status_code}")

# Step 5: Verify
print("\nVerifying...")
r = requests.get(
    f"{SUPABASE_URL}/rest/v1/violations",
    headers=headers,
    params={"select": "violation_id,penalty_amount,status"},
    timeout=30,
)
final = r.json()
print(f"Final violations: {len(final)}")
final_total = sum(v.get("penalty_amount", 0) for v in final)
print(f"Final total penalties: Rs.{final_total:,}")
for v in final:
    vid = v["violation_id"][:8]
    print(f"  {vid} = Rs.{v['penalty_amount']:,} ({v['status']})")

print(f"\nDone! Total penalties = Rs.{final_total:,} (was Rs.{sum(d.get('penalty_amount', 0) for d in data):,})")
