from fastapi import FastAPI

from app.db import Base, engine
from app.routers import auth, blocklist, reports, sessions

# Slice 1: create_all() against whatever DATABASE_URL points at (SQLite by
# default). A real Postgres deployment should switch to Alembic migrations
# (already a dependency) before this touches production data.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Crew Up Platform API", version="0.1.0")

app.include_router(auth.router)
app.include_router(sessions.router)
app.include_router(reports.router)
app.include_router(blocklist.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
