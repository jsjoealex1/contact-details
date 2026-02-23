from app.api.health import router as health_router
from app.api.people import router as people_router
from app.api.admin import router as admin_router

__all__ = ["health_router", "people_router", "admin_router"]
