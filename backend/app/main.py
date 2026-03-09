"""
FastAPI Application Entry Point — AI Job Hunter System
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.database import init_db
from app.api import jobs, applications, resume, analytics, profile


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: initialize database tables
    await init_db()
    yield
    # Shutdown: nothing needed


app = FastAPI(
    title="AI Job Hunter System",
    description="Production-grade job discovery, matching, and tracking platform for Darshan T",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(jobs.router)
app.include_router(applications.router)
app.include_router(resume.router)
app.include_router(analytics.router)
app.include_router(profile.router)


# ── Health Check ──────────────────────────────────────────────────────────────
@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok", "version": "1.0.0", "service": "AI Job Hunter System"}


@app.get("/", tags=["root"])
async def root():
    return {
        "message": "Welcome to AI Job Hunter System API",
        "docs": "/docs",
        "health": "/health",
    }
