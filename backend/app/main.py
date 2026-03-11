from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import alerts, analysis, dashboard, demo, detection, logs
from app.db.database import Base, engine


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SOC Log Analysis MVP",
    version="0.1.0",
    description="Educational AI-assisted log analysis and anomaly detection platform.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(logs.router, prefix="/api/logs", tags=["logs"])
app.include_router(detection.router, prefix="/api/detection", tags=["detection"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["alerts"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["analysis"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["dashboard"])
app.include_router(demo.router, prefix="/api/demo", tags=["demo"])


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
