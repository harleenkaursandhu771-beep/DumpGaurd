create extension if not exists "pgcrypto";

create table if not exists dumps (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    dump_id text unique,
    image_url text,
    lat double precision,
    lng double precision,
    severity text,
    confidence double precision,
    coverage_percent double precision,
    detected_at timestamptz,
    source text,
    status text,
    contractor_id text,
    bounding_boxes jsonb default '[]'::jsonb,
    waste_types jsonb default '[]'::jsonb,
    composition jsonb default '[]'::jsonb,
    reasoning text
);

create table if not exists contractors (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    contractor_id text unique,
    name text not null,
    company text not null,
    phone text,
    email text,
    qr_code_url text,
    total_permits integer default 0,
    violations_count integer default 0,
    rating double precision default 5.0,
    registered_at timestamptz
);

create table if not exists permits (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    permit_id text unique,
    contractor_id text,
    project_name text,
    address text,
    lat double precision,
    lng double precision,
    floor_area_sqm double precision,
    floors integer,
    project_type text,
    material_type text,
    estimated_debris_tonnes double precision,
    issued_date timestamptz,
    expiry_date timestamptz,
    status text default 'active',
    disposal_confirmed boolean default false
);

create table if not exists violations (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    violation_id text unique,
    contractor_id text,
    dump_id text,
    permit_id text,
    violation_type text,
    penalty_amount double precision default 0,
    notice_pdf_url text,
    issued_at timestamptz,
    status text,
    location text,
    deviation_percent double precision
);

create table if not exists citizen_reports (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    report_id text unique,
    image_url text,
    lat double precision,
    lng double precision,
    description text,
    reported_at timestamptz,
    status text
);

create table if not exists facilities (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    facility_id text unique,
    name text not null,
    address text,
    lat double precision,
    lng double precision,
    capacity_total_tonnes double precision default 0,
    capacity_used_tonnes double precision default 0,
    accepted_materials jsonb default '[]'::jsonb,
    operating_hours text,
    queue_count integer default 0,
    status text default 'active',
    facility_type text
);

create table if not exists disposal_receipts (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    receipt_id text unique,
    permit_id text,
    contractor_id text,
    facility_id text,
    actual_weight_tonnes double precision default 0,
    "timestamp" timestamptz,
    qr_scan_data text,
    mismatch_flagged boolean default false
);

create table if not exists alerts (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    alert_id text unique,
    type text,
    ref_id text,
    image_url text,
    location text,
    lat double precision,
    lng double precision,
    severity text,
    message text,
    resolved boolean default false
);

create table if not exists truck_sightings (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    sighting_id text unique,
    camera_id text,
    lat double precision,
    lng double precision,
    "timestamp" timestamptz,
    detected boolean default false,
    vehicle_count integer default 0,
    vehicle_types jsonb default '[]'::jsonb,
    license_plates jsonb default '[]'::jsonb,
    confidence double precision default 0,
    suspicious boolean default false,
    reasoning text,
    image_url text
);

create table if not exists registered_trucks (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    truck_id text unique,
    plate text,
    contractor_id text,
    vehicle_type text,
    permit_ids jsonb default '[]'::jsonb,
    registered_at timestamptz
);

create table if not exists bookings (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    booking_id text unique,
    facility_id text,
    facility_name text,
    contractor_id text,
    booked_at timestamptz default now(),
    status text default 'confirmed'
);

create table if not exists system_stats_counter (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    counter_name text unique,
    "dumps.total" double precision default 0,
    "dumps.pending" double precision default 0,
    "dumps.resolved" double precision default 0,
    "dumps.minor" double precision default 0,
    "dumps.moderate" double precision default 0,
    "dumps.severe" double precision default 0,
    "violations.total" double precision default 0,
    "violations.total_penalties" double precision default 0,
    "violations.paid" double precision default 0,
    "facilities.total" double precision default 0,
    "facilities.capacity_total_tonnes" double precision default 0,
    "facilities.capacity_used_tonnes" double precision default 0,
    "contractors.total" double precision default 0,
    "citizen_reports.total" double precision default 0,
    "citizen_reports.pending" double precision default 0,
    "permits.total" double precision default 0,
    "permits.active" double precision default 0,
    "truck_sightings.total" double precision default 0,
    "alerts.unresolved" double precision default 0
);

-- Optional: used by schema_setup.py to avoid double-seeding.
create table if not exists _seed_markers (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    marker_name text unique,
    seeded_at timestamptz
);

insert into system_stats_counter (counter_name)
values ('stats_counter')
on conflict (counter_name) do nothing;

-- Migration: add expiry_date and status to permits (safe to re-run)
ALTER TABLE permits ADD COLUMN IF NOT EXISTS expiry_date timestamptz;
ALTER TABLE permits ADD COLUMN IF NOT EXISTS status text DEFAULT 'active';
-- Backfill existing records
UPDATE permits SET expiry_date = issued_date + INTERVAL '365 days' WHERE expiry_date IS NULL AND issued_date IS NOT NULL;
UPDATE permits SET status = CASE WHEN disposal_confirmed = true THEN 'completed' ELSE 'active' END WHERE status IS NULL;
