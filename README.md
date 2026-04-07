# 🏗️ DumpGuard — C&D Waste Monitoring System

AI-powered Construction & Demolition waste monitoring system for Bengaluru, India.

---

## Quick Start

### 1. Firebase Setup
Complete the instructions in **[FIREBASE_SETUP.md](./FIREBASE_SETUP.md)**

### 2. Place Credentials
Put `firebase-key.json` in this project folder (next to `main.py`)

Optional for Storage URLs:
- Set `FIREBASE_STORAGE_BUCKET` in `.env` (example: `your-project-id.appspot.com`)

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Seed Sample Data
```bash
python schema_setup.py
```

### 5. Start the Server
```bash
uvicorn main:app --reload
```

### 6. Open the Dashboard
Open **http://localhost:8000** in your browser

### 7. Login Credentials (defaults)
- Public: `public` / `public123`
- Gov: `gov` / `gov123`
- Company: `company` / `company123`
- Override using auth vars in `.env`

---

## Project Structure

```
dumpgaurd/
├── dg.html              ← Frontend dashboard
├── main.py              ← FastAPI application
├── firebase_config.py   ← Firebase initialization
├── schema_setup.py      ← Seeds sample data into Firestore
├── requirements.txt     ← Python dependencies
├── .env                 ← Configuration variables
├── firebase-key.json    ← Firebase credentials (you create this)
├── ai/
│   └── detector.py      ← YOLOv8 image detection
├── routes/
│   ├── dumps.py         ← Dump detection & history
│   ├── contractors.py   ← Contractor & permit management
│   ├── facilities.py    ← Facility lookup
│   ├── violations.py    ← Violation notices
│   └── citizen.py       ← Citizen reporting
├── utils/
│   ├── pdf_generator.py ← Violation notice PDFs
│   ├── qr_generator.py  ← QR code generation
│   └── heatmap.py       ← GeoJSON & heatmap data
├── static/              ← Generated files
├── README.md
└── FIREBASE_SETUP.md
```

---

## API Endpoints

| Method | Endpoint | Description | Example Body |
|--------|----------|-------------|--------------|
| `POST` | `/api/detect-dump` | Upload image + GPS → AI detection | `FormData: image, lat, lng, source` |
| `POST` | `/api/contractor/register` | Register new contractor + QR | `FormData: name, company, phone, email` |
| `GET`  | `/api/contractors` | List all contractors | — |
| `POST` | `/api/permit/create` | Create permit + auto-estimate debris | `FormData: contractor_id, project_name, address, lat, lng, floor_area_sqm, floors, project_type, material_type` |
| `POST` | `/api/disposal/confirm` | QR scan receipt + mismatch check | `FormData: permit_id, contractor_id, facility_id, actual_weight_tonnes, qr_scan_data` |
| `GET`  | `/api/heatmap` | GeoJSON of all dump locations | — |
| `GET`  | `/api/facilities` | All facilities (add `?lat=&lng=` for nearest) | `?lat=12.97&lng=77.59` |
| `POST` | `/api/violation/notice` | Generate PDF violation notice | `FormData: contractor_id, dump_id, permit_id, violation_type, severity` |
| `GET`  | `/api/dashboard/stats` | Dashboard summary statistics | — |
| `POST` | `/api/citizen/report` | Public citizen report (no auth) | `FormData: image, lat, lng, description` |
| `GET`  | `/api/dumps/history` | Paginated dump list with filters | `?page=1&limit=20&severity=severe&status=pending` |
| `GET`  | `/api/violations` | List all violations | — |
| `GET`  | `/api/citizen/reports` | List all citizen reports | — |
| `GET`  | `/api/health` | Health check | — |
| `GET`  | `/api/system/status` | Runtime mode (`live` vs `demo`) | — |
| `POST` | `/api/auth/login` | Role-based login | `{"identifier":"gov","password":"gov123","role":"gov"}` |
| `GET`  | `/api/auth/me` | Validate bearer session token | Header: `Authorization: Bearer <token>` |

---

## API Response Format

All endpoints return this consistent format:

```json
{
  "success": true,
  "data": { ... },
  "error": null
}
```

---

## Example API Calls

### Detect a Dump
```bash
curl -X POST http://localhost:8000/api/detect-dump \
  -F "image=@dump_photo.jpg" \
  -F "lat=12.9716" \
  -F "lng=77.5946" \
  -F "source=drone"
```

### Register a Contractor
```bash
curl -X POST http://localhost:8000/api/contractor/register \
  -F "name=John Doe" \
  -F "company=Doe Builders" \
  -F "phone=+91-9999999999" \
  -F "email=john@doebuilders.com"
```

### Get Nearest Facilities
```bash
curl "http://localhost:8000/api/facilities?lat=12.9716&lng=77.5946"
```

### Get Dashboard Stats
```bash
curl http://localhost:8000/api/dashboard/stats
```

---

## Tech Stack

- **Backend:** FastAPI + Python
- **Database:** Firebase Firestore
- **Storage:** Firebase Cloud Storage
- **AI:** YOLOv8 (Ultralytics)
- **Maps:** Leaflet.js + GeoJSON
- **PDF:** ReportLab
- **QR:** qrcode library

---

## License

MIT
