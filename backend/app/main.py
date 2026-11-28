from fastapi import FastAPI

from app.api.health import router

app = FastAPI(title="JavArchive", version="0.0.1", docs_url="/api/docs",
              redoc_url=None, openapi_url="/api/openapi.json")
app.include_router(router, prefix="/api/v1", tags=["system"])
