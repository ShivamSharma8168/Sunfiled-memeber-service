
# Sunfield Member Service

A tenant-aware member ingestion and golden-record service built with
FastAPI, PostgreSQL, SQLAlchemy, and Docker.

## Features

- Idempotent member ingestion
- Conservative duplicate matching and golden-record merging
- Source ID aliases and merge audit
- Claims ingestion with fingerprint-based deduplication
- Tenant-scoped member search and lookup
- Consent-aware prioritization
- Outreach outcome persistence
- Asynchronous ingestion jobs with a PostgreSQL-backed worker
- Health, readiness, and admin status endpoints

## Run locally with Docker

1. Copy `.env.example` to `.env`.
2. Set a strong PostgreSQL password and matching DATABASE_URL.
3. Initialize the database:

   docker compose up --build -d db
   docker compose run --rm api python -m app.init_db

4. Start the application:

   docker compose up --build -d

5. Open http://localhost:8000/docs

## Main endpoints

- GET /healthz
- GET /readyz
- POST /v1/ingest
- GET /v1/ingest/{job_id}
- GET /v1/members/{member_id}
- GET /v1/members
- GET /v1/care-managers/{manager_id}/members
- POST /v1/outreach
- GET /admin/status

## Data assumptions

- Source member IDs are retained as aliases.
- Phone number alone is never sufficient for a merge.
- Conflicting consent resolves to the most restrictive value.
- Revoked and unknown consent members are excluded from actionable outreach.
- Claims are deduplicated using a deterministic fingerprint.
- Claims do not automatically close care gaps.
- Uncertain matches remain separate and are flagged for review.

## Architecture

FastAPI exposes tenant-scoped APIs. PostgreSQL stores source records,
golden members, aliases, claims, outreach events, merge audits, and jobs.
A separate worker claims queued jobs and processes member and claim exports.
Idempotent persistence allows repeated ingestion without duplicate records.
