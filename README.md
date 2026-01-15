📦 Lyftr – Secure Webhook Processing Service

This repository contains a containerized backend service built using FastAPI and SQLite.
The service is designed to reliably ingest inbound message webhooks, ensure exactly-once processing, and expose query and analytics APIs with production-grade observability.

The system is intentionally kept minimal while demonstrating correctness, robustness, and operational readiness.

✨ Key Capabilities

🔐 Secure Webhook Ingestion

HMAC-SHA256 signature verification

Protection against replay & tampering

🔁 Exactly-Once Processing

Idempotency enforced via database constraints

📚 Message Query API

Pagination, filtering, and search

📊 Analytics Endpoint

Sender-level statistics and time bounds

❤️ Health & Readiness Probes

Suitable for container orchestration

📈 Prometheus-style Metrics

Request counts, webhook outcomes, latency buckets

🐳 Dockerized Setup

Fully reproducible using Docker Compose

🧾 Structured JSON Logs

One log entry per request for easy aggregation

🏗️ Architecture Overview
FastAPI (HTTP Layer)
   │
   ├── /webhook        → Secure ingestion
   ├── /messages       → Query interface
   ├── /stats          → Aggregations
   ├── /metrics        → Observability
   └── /health/*       → Probes
        │
        ▼
SQLite (Persistent Storage)


The service follows 12-factor app principles, with configuration fully driven by environment variables.

🚀 Running the Service
Prerequisites

Docker Desktop

Docker Compose (v2)

Start the application
docker compose up --build


The API will be available at:

http://localhost:8000

🔧 Configuration

All configuration is provided via environment variables:

Variable	Purpose
WEBHOOK_SECRET	Secret key for HMAC verification
DATABASE_URL	SQLite database location

Example used in Docker:

DATABASE_URL=sqlite:////data/app.db
WEBHOOK_SECRET=testsecret

📩 Webhook API
Endpoint
POST /webhook

Expected JSON Payload
{
  "message_id": "m1",
  "from": "+919876543210",
  "to": "+14155550100",
  "ts": "2025-01-15T10:00:00Z",
  "text": "Hello"
}

Security

Request must include header:

X-Signature: <HMAC_SHA256(secret, raw_body)>


Invalid or missing signatures return 401

Invalid payloads return 422

Behavior

First valid request → message stored

Duplicate message_id → ignored (idempotent)

Response is always:

{ "status": "ok" }

📜 Messages API
Endpoint
GET /messages

Supported Query Parameters

limit (1–100, default 50)

offset (default 0)

from (exact sender match)

since (ISO-8601 timestamp)

q (substring search in message text)

Response Format
{
  "data": [...],
  "total": 10,
  "limit": 2,
  "offset": 0
}


Results are deterministically ordered by timestamp, then message_id.

📊 Stats API
Endpoint
GET /stats

Returns

Total messages

Unique sender count

Top senders (up to 10)

First and last message timestamps

❤️ Health Probes
Endpoint	Description
/health/live	Confirms app process is running
/health/ready	Confirms DB connectivity + configuration
📈 Metrics
Endpoint
GET /metrics


Exposes Prometheus-compatible metrics including:

HTTP request counts

Webhook result counts

Request latency buckets

🧠 Design Notes

FastAPI chosen for async support and strict validation

SQLite used intentionally to keep deployment simple

Idempotency handled at the database level for correctness

No external services required to run the system

Observability first: logs, metrics, and health checks included

🛠️ Setup Used

VS Code

Docker Desktop

Occasional use of AI tooling for validation and refactoring