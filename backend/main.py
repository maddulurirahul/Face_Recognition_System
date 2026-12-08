from contextlib import asynccontextmanager
import os

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.models import Admin, Attendance, FaceEmbedding, Person, BiometricConsent
from app.security import get_current_admin
from app.cors_config import get_cors_settings, validate_production_startup


cors_origins, cors_methods, cors_headers, cors_credentials = get_cors_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    validate_production_startup()
    if os.getenv("ENVIRONMENT", "development").strip().lower() != "production":
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="FaceLog AI API",
    description="AI-Powered Face Recognition Attendance Management System",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow React frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=cors_credentials,
    allow_methods=cors_methods,
    allow_headers=cors_headers,
)

# Import Face Detection Router
from app.routes.face_routes import router as face_router
from app.routes.people_routes import router as people_router
from app.routes.attendance_routes import router as attendance_router
from app.routes.reports_routes import router as reports_router
from app.routes.auth_routes import router as auth_router

# Public administrator login router
app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])

# Register protected application routers
app.include_router(
    face_router,
    prefix="/api/face-detection",
    tags=["Face Detection"],
    dependencies=[Depends(get_current_admin)],
)

app.include_router(
    people_router,
    prefix="/api/people",
    tags=["People Management"],
    dependencies=[Depends(get_current_admin)],
)

app.include_router(
    attendance_router,
    prefix="/api/attendance",
    tags=["Student Attendance"],
    dependencies=[Depends(get_current_admin)],
)

app.include_router(
    reports_router,
    prefix="/api/reports",
    tags=["Student Reports"],
    dependencies=[Depends(get_current_admin)],
)


@app.get("/")
def home():
    return {
        "message": "Welcome to FaceLog AI!",
        "status": "Backend is running"
    }


@app.get("/api/health")
def health():
    return {
        "status": "success",
        "message": "FaceLog AI API is healthy"
    }
