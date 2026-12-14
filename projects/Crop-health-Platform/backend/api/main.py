import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config.settings import settings
from backend.api.routes.auth import router as auth_router
from backend.api.routes.observations import router as observations_router
from backend.api.routes.fields import router as fields_router
from backend.api.routes.weather import router as weather_router
from backend.api.routes.expert_review import router as expert_review_router
from backend.api.routes.alerts import router as alerts_router
from backend.api.routes.digital_twin import router as digital_twin_router
from backend.api.routes.reports import router as reports_router
from backend.api.routes.tts_media import router as tts_media_router
from backend.services.media import router as persistent_media_router
from communication.tts.tts_media import cleanup_stale_media


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: clean orphaned TTS files
    try:
        cleanup_stale_media()
    except Exception as e:
        print(f"Notice: cleanup_stale_media encountered {e}")

    # Startup: launch the surveillance background monitor
    monitor_task = None
    try:
        from surveillance.aggregation.monitor import run_monitor
        monitor_task = asyncio.create_task(
            run_monitor(),
            name="surveillance-monitor",
        )
    except Exception as e:
        print(f"Notice: surveillance monitor failed to start: {e}")
        monitor_task = None

    try:
        yield
    finally:
        # Shutdown: cancel the surveillance monitor gracefully
        if monitor_task is not None and not monitor_task.done():
            monitor_task.cancel()
            try:
                await monitor_task
            except (asyncio.CancelledError, Exception):
                pass


app = FastAPI(
    title="Crop Health Surveillance Platform API",
    version="1.1.0",
    description="Official API for Farmer App, Official Dashboard, AI Image Detection, and Outbreak Surveillance.",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routers under API V1
app.include_router(auth_router)
app.include_router(observations_router)
app.include_router(fields_router)
app.include_router(weather_router)
app.include_router(expert_review_router)
app.include_router(expert_review_router, prefix="/api/v1/expert", tags=["expert"])
app.include_router(alerts_router)
app.include_router(digital_twin_router)
app.include_router(reports_router)
app.include_router(tts_media_router)
app.include_router(persistent_media_router)


@app.get("/health", tags=["system"])
async def health_check():
    return {
        "status": "healthy",
        "version": "1.1.0",
        "subsystems": {
            "ai_pipeline": "operational",
            "surveillance": "operational",
            "gis": "operational",
            "advisory": "operational",
        }
    }