"""
PulseOps API Server
"""

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import APIRouter
import os

app = FastAPI(title="PulseOps", version="1.8.0")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "..", "static")
TEMPLATE_DIR = os.path.join(BASE_DIR, "..", "templates")

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATE_DIR)

router = APIRouter(prefix="/api/v1")


@router.get("/overview")
async def overview():
    return {
        "servers_monitored": 512,
        "containers_monitored": 2147,
        "incidents_today": 3,
        "predicted_incidents": 7,
        "avg_response_ms": 18,
        "uptime_pct": 99.98,
        "tokens_used": 2400000000
    }


@router.get("/services")
async def services():
    return {
        "services": [
            {"name": "api-gateway", "status": "healthy", "cpu": 34, "mem": 62, "latency": 12},
            {"name": "payment-svc", "status": "healthy", "cpu": 28, "mem": 55, "latency": 18},
            {"name": "user-svc", "status": "degraded", "cpu": 78, "mem": 81, "latency": 45},
            {"name": "notification-svc", "status": "healthy", "cpu": 15, "mem": 40, "latency": 8},
            {"name": "analytics-svc", "status": "healthy", "cpu": 42, "mem": 58, "latency": 22},
        ]
    }


@router.get("/incidents")
async def incidents():
    return {
        "incidents": [
            {"id": "inc-001", "title": "High memory usage on user-svc", "severity": "warning", "predicted": True},
            {"id": "inc-002", "title": "Payment gateway timeout spike", "severity": "critical", "predicted": False},
            {"id": "inc-003", "title": "Disk space low on log-server", "severity": "warning", "predicted": True},
        ]
    }


@router.get("/deployments")
async def deployments():
    return {
        "recent": [
            {"service": "api-gateway", "version": "v2.14.3", "risk": 3, "status": "rolled-out"},
            {"service": "payment-svc", "version": "v1.8.7", "risk": 7, "status": "canary"},
            {"service": "user-svc", "version": "v3.2.1", "risk": 2, "status": "deployed"},
        ]
    }


app.include_router(router)


@app.get("/")
async def dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8700)
