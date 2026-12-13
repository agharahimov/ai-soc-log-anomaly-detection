from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.routes import alerts, analysis, dashboard, demo, detection, logs
from app.db.database import Base, engine
from app.services.ingestion import MAX_UPLOAD_BYTES
from app.services.parsing import IngestionError


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="SOC Log Analysis & Anomaly Detection", version="0.2.0", lifespan=lifespan)


class LocalRequestMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"POST", "PATCH"}:
            await self.app(scope, receive, send)
            return
        request = Request(scope)
        origin = request.headers.get("origin")
        expected_origin = f'{scope["scheme"]}://{request.headers.get("host")}'
        if origin and origin != expected_origin:
            await JSONResponse({"detail": "Cross-origin write rejected"}, status_code=403)(scope, receive, send)
            return

        # Bound actual bytes before the multipart parser can spool an oversized upload.
        if scope["path"] == "/api/logs/upload":
            limit = MAX_UPLOAD_BYTES + 64 * 1024
        else:
            limit = 64 * 1024
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > limit:
                await JSONResponse({"detail": "Request body too large"}, status_code=413)(scope, receive, send)
                return
            if not message.get("more_body"):
                break

        async def replay():
            nonlocal body
            if body is None:
                return await receive()
            payload = bytes(body)
            body = None
            return {"type": "http.request", "body": payload, "more_body": False}

        await self.app(scope, replay, send)


app.add_middleware(LocalRequestMiddleware)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])

app.include_router(logs.router, prefix="/api/logs", tags=["logs"])
app.include_router(detection.router, prefix="/api/detection", tags=["detection"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["alerts"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["analysis"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["dashboard"])
app.include_router(demo.router, prefix="/api/demo", tags=["demo"])


@app.exception_handler(IngestionError)
def invalid_input(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=exc.status_code)


@app.exception_handler(OperationalError)
def database_error(request, exc):
    return JSONResponse({"detail": "Database is temporarily unavailable"}, status_code=503)


@app.get("/api/health")
def health() -> dict[str, str]:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok"}
