from fastapi import FastAPI, Request, HTTPException, Query, Response
from app.models import MessageIn
from app.storage import init_db, insert_message, list_messages, get_stats, DB_PATH
from app.metrics import http_requests_total, webhook_requests_total, request_latency_ms
from app.config import WEBHOOK_SECRET
import time, uuid, hmac, hashlib, sqlite3
import os


app = FastAPI()

@app.on_event("startup")
def startup():
    init_db()

# routes (/webhook, /messages, /stats, /health, /metrics)

def verify_signature(secret: str, body: bytes, signature: str) -> bool:
    expected = hmac.new(
        key=secret.encode(),
        msg=body,
        digestmod=hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


@app.get("/")
def home():
    return {"message": "API is working"}

@app.post("/webhook")
async def webhook(request: Request):
    secret = os.getenv("WEBHOOK_SECRET")
    if not secret:
        raise HTTPException(status_code=500, detail="WEBHOOK_SECRET not set")

    signature = request.headers.get("X-Signature")
    body = await request.body()

    if not signature or not verify_signature(secret, body, signature):
        webhook_requests_total["invalid_signature"] += 1
        raise HTTPException(status_code=401, detail="invalid signature")

    try:
        data = await request.json()
        msg = MessageIn(**data)
    except Exception:
        webhook_requests_total["validation_error"] += 1
        raise

    inserted = insert_message(msg)

    result = "created" if inserted else "duplicate"
    webhook_requests_total[result] += 1

    print({
        "level": "INFO",
        "message_id": msg.message_id,
        "dup": not inserted,
        "result": result
    })

    return {"status": "ok"}


@app.get("/messages")
def get_messages(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    from_: str = Query(None, alias="from"),
    since: str = None,
    q: str = None
):
    data, total = list_messages(limit, offset, from_, since, q)

    return {
        "data": data,
        "total": total,
        "limit": limit,
        "offset": offset
    }

@app.get("/stats")
def stats():
    return get_stats()

@app.get("/health/live")
def live():
    return {"status": "ok"}

@app.get("/health/ready")
def ready(response: Response):
    if not os.getenv("WEBHOOK_SECRET"):
        response.status_code = 503
        return {"status": "not ready", "reason": "WEBHOOK_SECRET not set"}

    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("SELECT 1")
        conn.close()
    except Exception:
        response.status_code = 503
        return {"status": "not ready", "reason": "db not reachable"}

    return {"status": "ok"}

@app.get("/metrics")
def metrics():
    lines = []

    for (path, status), count in http_requests_total.items():
        lines.append(
            f'http_requests_total{{path="{path}",status="{status}"}} {count}'
        )

    for result, count in webhook_requests_total.items():
        lines.append(
            f'webhook_requests_total{{result="{result}"}} {count}'
        )

    if request_latency_ms:
        for b in [100, 500]:
            bucket_count = sum(1 for x in request_latency_ms if x <= b)
            lines.append(f'request_latency_ms_bucket{{le="{b}"}} {bucket_count}')
        lines.append(f'request_latency_ms_bucket{{le="+Inf"}} {len(request_latency_ms)}')
        lines.append(f'request_latency_ms_count {len(request_latency_ms)}')

    return Response("\n".join(lines), media_type="text/plain")