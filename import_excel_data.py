import pandas as pd
import uuid
import datetime
import os
import shutil
from supabase_config import db

def import_excel_data_robust():
    temp_path = 'temp_dataset_ingest.xlsx'
    try:
        # 1. Load data
        print("Reading Excel data...")
        shutil.copy2('dumpguard dataset1.xlsx', temp_path)
        df = pd.read_excel(temp_path)
        
        # 2. Contractors
        contractors = list(db.collection('contractors').stream())
        contractor_ids = [c.to_dict().get('contractor_id') for c in contractors] if contractors else ['contractor-001', 'contractor-003']

        # 4. Ingest
        print(f"Ingesting up to {len(df)} records...")
        new_violations = []
        total_penalties = 0
        
        for i, row in df.iterrows():
            # Skip if Case ID is missing
            raw_vid = row.get('Case ID')
            if pd.isnull(raw_vid):
                continue
                
            vid = str(raw_vid).strip()
            
            # Penalty handling (handle NaN/None)
            raw_fine = row.get('Fine')
            try:
                penalty = float(raw_fine) if not pd.isnull(raw_fine) else 1400.0
            except (ValueError, TypeError):
                penalty = 1400.0
            
            location = str(row.get('Location', 'Bengaluru')).strip()
            if location == 'nan': location = 'Bengaluru'
            
            violation_desc = str(row.get('Violation', 'illegal_dumping')).strip()
            if violation_desc == 'nan': violation_desc = 'illegal_dumping'
            
            # Date handling
            dt = row.get('Date of recording the image')
            if pd.isnull(dt):
                dt = datetime.datetime.now().isoformat()
            else:
                dt = str(dt)

            violation_doc = {
                "violation_id": vid,
                "contractor_id": contractor_ids[i % len(contractor_ids)],
                "dump_id": "",
                "permit_id": "",
                "violation_type": violation_desc,
                "penalty_amount": penalty,
                "location": location,
                "issued_at": dt,
                "status": str(row.get('Status', 'issued')).lower(),
                "notice_pdf_url": ""
            }
            if violation_doc['status'] == 'nan': violation_doc['status'] = 'issued'
            
            try:
                db.collection("violations").document(vid).set(violation_doc)
            except Exception:
                # FALLBACK: If 'location' column is missing in DB, put it in violation_type
                try:
                    violation_doc.pop('location', None)
                    violation_doc['violation_type'] = f"[{location}] {violation_desc}"
                    db.collection("violations").document(vid).set(violation_doc)
                except Exception as e2:
                    print(f"  Error on row {i}: {e2}")
                    continue
            
            new_violations.append(vid)
            total_penalties += penalty
            if (i+1) % 100 == 0:
                print(f"  Processed {i+1} rows...")

        # 5. Update stats
        print("Updating stats counter...")
        from utils.stats_counter import _stats_ref
        ref = _stats_ref(db)
        snap = ref.get()
        current = snap.to_dict() if snap.exists else {"counter_name": "stats_counter"}
        current["violations.total"] = len(new_violations)
        current["violations.total_penalties"] = total_penalties
        current["violations.paid"] = len([v for v in df['Status'].tolist() if str(v).lower() == 'paid'])
        ref.set(current, merge=True)

        print(f"✅ Successfully imported {len(new_violations)} violations with fallback coverage.")
        print(f"💰 Total Penalties: ₹{total_penalties:,}")

    except Exception as e:
        print(f"❌ Critical error during import: {str(e)}")
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

if __name__ == "__main__":
    import_excel_data_robust()
