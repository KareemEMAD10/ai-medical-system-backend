from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from app.core.config import settings
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import engine

# ==========================
# Import Routers
# ==========================
from app.api.v1.endpoints import (
    auth,
    patients,
    doctors,
    pharmacists,
    lab_techs,
    radiology_techs,
    admin,
    financial,
    ai_review,
    prices,
    notifications,
    users,
    appointments,
    patient_extra,
    patient_doctors,
    lab_routes,
    radiology_routes,
    pharmacy_routes,
    medications,
    service_requests,
    complaints,
    ratings,
    finance_manager,
    stock,
)

from app.api.v1.endpoints.ai_routes import router as ai_router

# ==========================
# Database
# ==========================
Base.metadata.create_all(bind=engine)

# ==========================
# FastAPI
# ==========================
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
)

# ==========================
# CORS Configuration
# ==========================
origins = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
    "https://ai-medical-system-frontend.vercel.app",
]

# Additional frontend URLs from environment
for key in ["FRONTEND_URL", "VITE_API_URL", "VERCEL_URL"]:
    val = os.getenv(key)
    if val:
        # VITE_API_URL could be the backend URL, but we want frontend origins
        # Only add if it looks like a frontend URL
        if "frontend" in val.lower() or "vercel" in val.lower() or val not in origins:
            origins.append(val)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================
# Include Routers
# ==========================
app.include_router(auth.router, prefix="/api/v1")
app.include_router(patients.router, prefix="/api/v1")
app.include_router(doctors.router, prefix="/api/v1")
app.include_router(pharmacists.router, prefix="/api/v1")
app.include_router(lab_techs.router, prefix="/api/v1")
app.include_router(radiology_techs.router, prefix="/api/v1")
app.include_router(prices.router, prefix="/api/v1")
app.include_router(ai_review.router, prefix="/api/v1")
app.include_router(financial.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")
app.include_router(notifications.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(appointments.router, prefix="/api/v1")
app.include_router(patient_extra.router, prefix="/api/v1")
app.include_router(patient_doctors.router, prefix="/api/v1")
app.include_router(lab_routes.router, prefix="/api/v1")
app.include_router(radiology_routes.router, prefix="/api/v1")
app.include_router(pharmacy_routes.router, prefix="/api/v1")
app.include_router(medications.router, prefix="/api/v1")
app.include_router(service_requests.router, prefix="/api/v1")
app.include_router(complaints.router, prefix="/api/v1")
app.include_router(ratings.router, prefix="/api/v1")
app.include_router(ai_router, prefix="/api/v1")
app.include_router(finance_manager.router, prefix="/api/v1")
app.include_router(stock.router, prefix="/api/v1")

# ==========================
# Create Directories
# ==========================
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.STATIC_DIR, exist_ok=True)
os.makedirs("uploads/radiology", exist_ok=True)
os.makedirs("uploads/avatars", exist_ok=True)

# ==========================
# Static Files
# ==========================
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")
app.mount("/static", StaticFiles(directory=settings.STATIC_DIR), name="static")

# ==========================
# Radiology Files
# ==========================
@app.get("/files/radiology/{scan_id}/{filename}")
async def serve_radiology_file(scan_id: int, filename: str):
    """
    Serve radiology images/files.
    """

    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")

    file_path = os.path.join(
        "uploads",
        "radiology",
        str(scan_id),
        filename,
    )

    if os.path.exists(file_path) and os.path.isfile(file_path):
        return FileResponse(
            file_path,
            headers={
                "Content-Disposition": "inline"
            },
        )

    raise HTTPException(
        status_code=404,
        detail="File not found",
    )


# ==========================
# Debug Files
# ==========================
@app.get("/debug-files")
async def debug_files():

    result = {}

    radiology_dir = "uploads/radiology"

    if os.path.exists(radiology_dir):

        result[radiology_dir] = os.listdir(radiology_dir)

        for item in os.listdir(radiology_dir):

            item_path = os.path.join(radiology_dir, item)

            if os.path.isdir(item_path):
                result[f"{radiology_dir}/{item}"] = os.listdir(item_path)

    avatars_dir = "uploads/avatars"

    if os.path.exists(avatars_dir):
        result[avatars_dir] = os.listdir(avatars_dir)

    return result


# ==========================
# Root
# ==========================
@app.get("/")
async def root():
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": settings.APP_VERSION,
    }


# ==========================
# Health Check
# ==========================
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
    }


# ==========================
# Run
# ==========================
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )