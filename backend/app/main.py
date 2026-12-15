from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.services import audit_service
from app.routers import operations, clinical_operations, messaging, reports, twilio
from app.routers import admin, appointments, auth, cashier, catalog, sales, users, purchases

settings = get_settings()
UPLOADS_DIR = Path(__file__).resolve().parents[1] / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title=settings.app_name,
    description="API del sistema de gestion para clinica veterinaria",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count", "X-Page", "X-Page-Size"],
)
class PublicUploads(StaticFiles):
    async def get_response(self, path, scope):
        if path.replace("\\", "/").split("/")[0] == "clinical":
            from starlette.exceptions import HTTPException
            raise HTTPException(404)
        return await super().get_response(path, scope)


public_uploads = PublicUploads(directory=UPLOADS_DIR)
app.mount("/uploads", public_uploads, name="uploads")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(admin.router)
app.include_router(cashier.router)
app.include_router(sales.router)
app.include_router(appointments.router)
app.include_router(catalog.router)
app.include_router(purchases.router)
app.include_router(operations.router)
app.include_router(clinical_operations.router)
app.include_router(messaging.router)
app.include_router(twilio.router)
app.include_router(reports.router)

# La API conserva las rutas locales y se publica además bajo /api para compartir
# dominio con el frontend. Ambos accesos usan las mismas dependencias/permisos.
api = FastAPI(title=settings.app_name, version="1.0.0")
api.dependency_overrides = app.dependency_overrides
for router in (auth.router, users.router, admin.router, cashier.router, sales.router, appointments.router, catalog.router, purchases.router, operations.router, clinical_operations.router, messaging.router, twilio.router, reports.router):
    api.include_router(router)
api.mount("/uploads", public_uploads, name="api-uploads")


@app.get("/")
def root():
    return {
        "app": settings.app_name,
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/ready")
def readiness_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return JSONResponse(status_code=503, content={"status": "unavailable"})
    return {"status": "ready"}


api.add_api_route("/health", health_check, methods=["GET"])
api.add_api_route("/ready", readiness_check, methods=["GET"])
app.mount("/api", api, name="same-origin-api")
from app.services.frontend_service import install_frontend
install_frontend(app)
