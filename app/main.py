from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.database import Base, engine
from app.core.rate_limiter import is_allowed
from app.routers import auth, tasks

# creates tables if they don't exist yet - fine for a project this size,
# would switch to Alembic migrations if this ever needed to run in prod
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Task Automation API",
    description="A small task management backend with rate limiting and caching.",
    version="1.0.0",
)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    # skip rate limiting on docs so I can actually browse /docs while testing
    if request.url.path in ("/docs", "/openapi.json", "/redoc"):
        return await call_next(request)

    identifier = request.client.host  # ip-based; would switch to user id if auth checked first
    if not is_allowed(identifier):
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many requests, slow down a bit"},
        )

    return await call_next(request)


@app.get("/health")
def health_check():
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(tasks.router)
