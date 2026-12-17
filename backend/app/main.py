"""Application entry point: connects middleware, error handling and routers."""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from . import models  # noqa: F401  (registers the tables)
from .core.errors import register_error_handlers
from .core.middleware import register_middleware
from .database import Base, engine, get_db
from .routers import auth, dashboard, disputes, milestones, projects, proposals, users, wallet


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)  # creates missing tables only
    yield


app = FastAPI(title="WorkMate API", version="0.6.0", lifespan=lifespan)
register_middleware(app)
register_error_handlers(app)
for router in (auth.router, users.router, projects.router, proposals.project_router,
               proposals.router, wallet.project_router, wallet.router, milestones.router,
               disputes.router, dashboard.router):
    app.include_router(router)


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"success": True, "data": {"status": "ok", "database": "connected",
                                      "tables": sorted(Base.metadata.tables)}}
