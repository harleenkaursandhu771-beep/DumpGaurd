"""
Schema Setup — Seeds sample data into Supabase tables.
Safe to run multiple times — checks for existing data before seeding.

Run: python schema_setup.py
"""

import os
import sys
import uuid
import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from supabase_config import db

SEED_MARKER_COLLECTION = "_seed_markers"


def is_already_seeded(marker_name: str) -> bool:
    """Check if a particular seed has already been run."""
    try:
        doc = db.collection(SEED_MARKER_COLLECTION).document(marker_name).get()
        return doc.exists
    except Exception:
        # Table may not exist in Supabase; proceed without markers.
        return False


def mark_as_seeded(marker_name: str):
    """Mark a seed as completed."""
    try:
        db.collection(SEED_MARKER_COLLECTION).document(marker_name).set(
            {"seeded_at": datetime.datetime.now().isoformat()}
        )
    except Exception:
        return


def seed_facilities():
    """Seed 5 real Bengaluru C&D waste processing facilities."""
    if is_already_seeded("facilities"):
        print("Facilities already seeded, skipping...")
        return

    facilities = [
        {
            "facility_id": "facility-001",
            "name": "BBMP C&D Waste Processing Plant, Doddabidarakallu",
            "address": "Doddabidarakallu, Bengaluru North, Karnataka - 560073",
            "lat": 13.0583,
            "lng": 77.5109,
            "capacity_total_tonnes": 5000,
            "capacity_used_tonnes": 2100,
            "accepted_materials": ["concrete", "bricks", "tiles", "soil", "mixed"],
            "operating_hours": "06:00 - 18:00",
            "queue_count": 3
        },
        {
            "facility_id": "facility-002",
            "name": "Terra Firma C&D Recycling, Jigani",
            "address": "Jigani Industrial Area, Anekal Taluk, Bengaluru - 560105",
            "lat": 12.7833,
            "lng": 77.6333,
            "capacity_total_tonnes": 8000,
            "capacity_used_tonnes": 4500,
            "accepted_materials": ["concrete", "bricks", "asphalt", "metal", "wood"],
            "operating_hours": "07:00 - 19:00",
            "queue_count": 7
        },
        {
            "facility_id": "facility-003",
            "name": "Ramky Enviro C&D Facility, Bommasandra",
            "address": "Bommasandra Industrial Area, Bengaluru - 560099",
            "lat": 12.8009,
            "lng": 77.6930,
            "capacity_total_tonnes": 3500,
            "capacity_used_tonnes": 1800,
            "accepted_materials": ["concrete", "bricks", "tiles", "glass"],
            "operating_hours": "06:00 - 20:00",
            "queue_count": 2
        },
        {
            "facility_id": "facility-004",
            "name": "Sai C&D Waste Management, Yelahanka",
            "address": "Yelahanka New Town, Bengaluru - 560064",
            "lat": 13.1007,
            "lng": 77.5963,
            "capacity_total_tonnes": 6000,
            "capacity_used_tonnes": 3200,
            "accepted_materials": ["concrete", "metal", "wood", "plastic", "mixed"],
            "operating_hours": "07:00 - 18:00",
            "queue_count": 5
        },
        {
            "facility_id": "facility-005",
            "name": "Eco Green C&D Plant, Hoskote",
            "address": "Hoskote Industrial Area, Bengaluru Rural - 562114",
            "lat": 13.0701,
            "lng": 77.7989,
            "capacity_total_tonnes": 4500,
            "capacity_used_tonnes": 2000,
            "accepted_materials": ["concrete", "bricks", "soil", "asphalt", "tiles"],
            "operating_hours": "06:00 - 17:00",
            "queue_count": 4
        }
    ]

    for facility in facilities:
        db.collection("facilities").document(facility["facility_id"]).set(facility)
        print(f"  Facility: {facility['name']}")

    mark_as_seeded("facilities")
    print(f"Seeded {len(facilities)} facilities\n")


def seed_contractors():
    """Seed 3 sample contractors."""
    if is_already_seeded("contractors"):
        print("Contractors already seeded, skipping...")
        return

    contractors = [
        {
            "contractor_id": "contractor-001",
            "name": "Rajesh Kumar",
            "company": "Kumar Constructions Pvt Ltd",
            "phone": "+91-9876543210",
            "email": "rajesh@kumarconstructions.in",
            "qr_code_url": "",
            "total_permits": 3,
            "violations_count": 1,
            "rating": 4.5,
            "registered_at": "2025-01-15T10:30:00"
        },
        {
            "contractor_id": "contractor-002",
            "name": "Priya Sharma",
            "company": "Sharma Builders & Developers",
            "phone": "+91-9988776655",
            "email": "priya@sharmabuilders.com",
            "qr_code_url": "",
            "total_permits": 5,
            "violations_count": 0,
            "rating": 5.0,
            "registered_at": "2024-11-20T09:00:00"
        },
        {
            "contractor_id": "contractor-003",
            "name": "Mohammed Ismail",
            "company": "Ismail & Sons Demolition Co",
            "phone": "+91-9111222333",
            "email": "ismail@demolitionco.in",
            "qr_code_url": "",
            "total_permits": 2,
            "violations_count": 3,
            "rating": 3.0,
            "registered_at": "2025-03-10T14:15:00"
        }
    ]

    for c in contractors:
        db.collection("contractors").document(c["contractor_id"]).set(c)
        print(f"  Contractor: {c['name']} ({c['company']})")

    mark_as_seeded("contractors")
    print(f"Seeded {len(contractors)} contractors\n")


def seed_dumps():
    """Seed 10 sample dump incidents across Bengaluru."""
    if is_already_seeded("dumps"):
        print("Dumps already seeded, skipping...")
        return

    dumps = [
        {
            "dump_id": str(uuid.uuid4()),
            "image_url": "",
            "lat": 12.9352,
            "lng": 77.6245,
            "severity": "severe",
            "confidence": 0.92,
            "coverage_percent": 72.5,
            "detected_at": "2026-03-28T08:30:00",
            "source": "drone",
            "status": "pending",
            "contractor_id": "contractor-003"
        },
        {
            "dump_id": str(uuid.uuid4()),
            "image_url": "",
            "lat": 12.9716,
            "lng": 77.5946,
            "severity": "moderate",
            "confidence": 0.85,
            "coverage_percent": 45.0,
            "detected_at": "2026-03-29T14:00:00",
            "source": "camera",
            "status": "noticed",
            "contractor_id": "contractor-001"
        },
        {
            "dump_id": str(uuid.uuid4()),
            "image_url": "",
            "lat": 12.9141,
            "lng": 77.6411,
            "severity": "minor",
            "confidence": 0.68,
            "coverage_percent": 12.3,
            "detected_at": "2026-03-30T10:15:00",
            "source": "citizen",
            "status": "resolved",
            "contractor_id": ""
        },
        {
            "dump_id": str(uuid.uuid4()),
            "image_url": "",
            "lat": 13.0358,
            "lng": 77.5970,
            "severity": "severe",
            "confidence": 0.95,
            "coverage_percent": 83.1,
            "detected_at": "2026-03-31T06:45:00",
            "source": "satellite",
            "status": "pending",
            "contractor_id": ""
        },
        {
            "dump_id": str(uuid.uuid4()),
            "image_url": "",
            "lat": 12.9611,
            "lng": 77.6387,
            "severity": "moderate",
            "confidence": 0.78,
            "coverage_percent": 35.7,
            "detected_at": "2026-04-01T09:30:00",
            "source": "drone",
            "status": "pending",
            "contractor_id": "contractor-002"
        },
        {
            "dump_id": str(uuid.uuid4()),
            "image_url": "",
            "lat": 12.8456,
            "lng": 77.6631,
            "severity": "minor",
            "confidence": 0.55,
            "coverage_percent": 8.9,
            "detected_at": "2026-04-01T16:00:00",
            "source": "citizen",
            "status": "resolved",
            "contractor_id": ""
        },
        {
            "dump_id": str(uuid.uuid4()),
            "image_url": "",
            "lat": 13.0827,
            "lng": 77.5710,
            "severity": "severe",
            "confidence": 0.91,
            "coverage_percent": 68.4,
            "detected_at": "2026-04-02T07:00:00",
            "source": "camera",
            "status": "noticed",
            "contractor_id": "contractor-003"
        },
        {
            "dump_id": str(uuid.uuid4()),
            "image_url": "",
            "lat": 12.9279,
            "lng": 77.5800,
            "severity": "moderate",
            "confidence": 0.82,
            "coverage_percent": 42.0,
            "detected_at": "2026-04-03T11:30:00",
            "source": "drone",
            "status": "pending",
            "contractor_id": "contractor-001"
        },
        {
            "dump_id": str(uuid.uuid4()),
            "image_url": "",
            "lat": 12.9900,
            "lng": 77.5500,
            "severity": "minor",
            "confidence": 0.60,
            "coverage_percent": 15.6,
            "detected_at": "2026-04-04T13:00:00",
            "source": "citizen",
            "status": "pending",
            "contractor_id": ""
        },
        {
            "dump_id": str(uuid.uuid4()),
            "image_url": "",
            "lat": 12.9080,
            "lng": 77.6850,
            "severity": "moderate",
            "confidence": 0.88,
            "coverage_percent": 52.3,
            "detected_at": "2026-04-05T08:15:00",
            "source": "camera",
            "status": "pending",
            "contractor_id": "contractor-002"
        }
    ]

    for dump in dumps:
        db.collection("dumps").document(dump["dump_id"]).set(dump)
        print(f"  Dump: {dump['severity']} at ({dump['lat']}, {dump['lng']})")

    mark_as_seeded("dumps")
    print(f"Seeded {len(dumps)} dump incidents\n")


def seed_permits_and_receipts():
    """Seed 2 sample permits with mismatched disposal receipts to demo violation flow."""
    if is_already_seeded("permits"):
        print("Permits already seeded, skipping...")
        return

    permit_1_id = str(uuid.uuid4())
    permit_2_id = str(uuid.uuid4())

    permits = [
        {
            "permit_id": permit_1_id,
            "contractor_id": "contractor-001",
            "project_name": "Indiranagar Apartment Complex Phase 2",
            "address": "12th Main, HAL 2nd Stage, Indiranagar, Bengaluru",
            "lat": 12.9784,
            "lng": 77.6408,
            "floor_area_sqm": 1200,
            "floors": 6,
            "project_type": "construction",
            "material_type": "mixed",
            "estimated_debris_tonnes": 432.0,
            "issued_date": "2026-01-15T10:00:00",
            "disposal_confirmed": True
        },
        {
            "permit_id": permit_2_id,
            "contractor_id": "contractor-003",
            "project_name": "Old Warehouse Demolition - Peenya",
            "address": "Peenya Industrial Area, Phase 1, Bengaluru",
            "lat": 13.0300,
            "lng": 77.5200,
            "floor_area_sqm": 800,
            "floors": 2,
            "project_type": "demolition",
            "material_type": "concrete",
            "estimated_debris_tonnes": 1040.0,
            "issued_date": "2026-02-20T09:30:00",
            "disposal_confirmed": True
        }
    ]

    # Disposal receipts with mismatches (>20% deviation)
    receipts = [
        {
            "receipt_id": str(uuid.uuid4()),
            "permit_id": permit_1_id,
            "contractor_id": "contractor-001",
            "facility_id": "",  # will fill with first facility
            "actual_weight_tonnes": 180.0,  # Estimated: 432T → huge mismatch!
            "timestamp": "2026-03-10T14:30:00",
            "qr_scan_data": "DUMPGUARD|DISPOSAL|scan_001",
            "mismatch_flagged": True  # 58% deviation
        },
        {
            "receipt_id": str(uuid.uuid4()),
            "permit_id": permit_2_id,
            "contractor_id": "contractor-003",
            "facility_id": "",
            "actual_weight_tonnes": 620.0,  # Estimated: 1040T → 40% deviation
            "timestamp": "2026-03-25T11:00:00",
            "qr_scan_data": "DUMPGUARD|DISPOSAL|scan_002",
            "mismatch_flagged": True  # 40% deviation
        }
    ]

    for p in permits:
        db.collection("permits").document(p["permit_id"]).set(p)
        print(f"  Permit: {p['project_name']}")

    for r in receipts:
        db.collection("disposal_receipts").document(r["receipt_id"]).set(r)
        flag = " MISMATCH" if r["mismatch_flagged"] else ""
        print(f"  Receipt: {r['actual_weight_tonnes']}T{flag}")

    mark_as_seeded("permits")
    print(f"Seeded {len(permits)} permits + {len(receipts)} receipts\n")


def seed_violations():
    """Seed sample violations for the mismatched receipts."""
    if is_already_seeded("violations"):
        print("Violations already seeded, skipping...")
        return

    violations = [
        {
            "violation_id": str(uuid.uuid4()),
            "contractor_id": "contractor-001",
            "dump_id": "",
            "permit_id": "",
            "violation_type": "disposal_weight_mismatch",
            "penalty_amount": 10000,
            "notice_pdf_url": "",
            "issued_at": "2026-03-12T10:00:00",
            "status": "issued"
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
            "status": "disputed"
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
            "status": "paid"
        }
    ]

    for v in violations:
        db.collection("violations").document(v["violation_id"]).set(v)
        print(f"  Violation: {v['violation_type']} - INR {v['penalty_amount']:,} ({v['status']})")

    mark_as_seeded("violations")
    print(f"Seeded {len(violations)} violations\n")


def seed_citizen_reports():
    """Seed sample citizen reports."""
    if is_already_seeded("citizen_reports"):
        print("Citizen reports already seeded, skipping...")
        return

    reports = [
        {
            "report_id": str(uuid.uuid4()),
            "image_url": "",
            "lat": 12.9550,
            "lng": 77.6100,
            "description": "Large pile of construction debris dumped near lake bund. Blocking pedestrian path.",
            "reported_at": "2026-04-01T08:00:00",
            "status": "verified"
        },
        {
            "report_id": str(uuid.uuid4()),
            "image_url": "",
            "lat": 12.9900,
            "lng": 77.6600,
            "description": "Truck caught dumping concrete waste near stormwater drain at midnight.",
            "reported_at": "2026-04-03T23:30:00",
            "status": "pending"
        },
        {
            "report_id": str(uuid.uuid4()),
            "image_url": "",
            "lat": 13.0100,
            "lng": 77.5800,
            "description": "Broken tiles and bricks dumped on empty plot. Been there for 2 weeks.",
            "reported_at": "2026-04-05T10:15:00",
            "status": "pending"
        }
    ]

    for r in reports:
        db.collection("citizen_reports").document(r["report_id"]).set(r)
        print(f"  Report: {r['description'][:60]}...")

    mark_as_seeded("citizen_reports")
    print(f"Seeded {len(reports)} citizen reports\n")


def refresh_stats_counter():
    """Best-effort stats counter refresh for dashboard cards."""
    try:
        dumps = [d.to_dict() for d in db.collection("dumps").stream()]
        contractors = [c.to_dict() for c in db.collection("contractors").stream()]
        violations = [v.to_dict() for v in db.collection("violations").stream()]
        facilities = [f.to_dict() for f in db.collection("facilities").stream()]
        citizen_reports = [r.to_dict() for r in db.collection("citizen_reports").stream()]
        permits = [p.to_dict() for p in db.collection("permits").stream()]

        payload = {
            "counter_name": "stats_counter",
            "dumps.total": len(dumps),
            "dumps.pending": sum(1 for d in dumps if d.get("status") == "pending"),
            "dumps.resolved": sum(1 for d in dumps if d.get("status") == "resolved"),
            "dumps.severe": sum(1 for d in dumps if d.get("severity") == "severe"),
            "dumps.moderate": sum(1 for d in dumps if d.get("severity") == "moderate"),
            "dumps.minor": sum(1 for d in dumps if d.get("severity") == "minor"),
            "violations.total": len(violations),
            "violations.paid": sum(1 for v in violations if v.get("status") == "paid"),
            "violations.total_penalties": sum(float(v.get("penalty_amount") or 0) for v in violations),
            "facilities.total": len(facilities),
            "facilities.capacity_total_tonnes": sum(float(f.get("capacity_total_tonnes") or 0) for f in facilities),
            "facilities.capacity_used_tonnes": sum(float(f.get("capacity_used_tonnes") or 0) for f in facilities),
            "contractors.total": len(contractors),
            "citizen_reports.total": len(citizen_reports),
            "citizen_reports.pending": sum(1 for r in citizen_reports if r.get("status") == "pending"),
            "permits.total": len(permits),
            "permits.active": sum(1 for p in permits if not p.get("disposal_confirmed", False)),
        }

        db.collection("system_stats_counter").document("stats_counter").set(payload)
        print("Stats counter refreshed.\n")
    except Exception:
        return


# ─── Main ────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("DumpGuard - Supabase Schema Setup & Data Seeder")
    print("=" * 60)
    print()

    seed_facilities()
    seed_contractors()
    seed_dumps()
    seed_permits_and_receipts()
    seed_violations()
    seed_citizen_reports()
    refresh_stats_counter()

    print("=" * 60)
    print("All seed data loaded successfully!")
    print("   Run: uvicorn main:app --reload")
    print("=" * 60)
