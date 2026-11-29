from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.auth import router as auth_router
from app.security.auth import require_admin
from app.api.catalog import router as catalog_router
from app.api.health import router
from app.api.plugins import router as plugin_router
from app.api.source_profiles import router as source_router
from app.api.tasks import router as task_router
from app.api.schedules import router as schedule_router
from app.api.merge import router as merge_router
from app.api.quality import router as quality_router
from app.api.search import router as search_router
from app.api.personal import router as personal_router
from app.api.system import router as system_router
from app.api.enrichment import router as enrichment_router
from app.security.policy import policy

app = FastAPI(title="JavArchive", version="1.0.0-rc.9", docs_url="/api/docs",
              redoc_url=None, openapi_url="/api/openapi.json")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(policy.hosts))
app.include_router(router, prefix="/api/v1", tags=["system"])
app.include_router(auth_router, prefix="/api/v1", tags=["auth"])
app.include_router(catalog_router, prefix="/api/v1", tags=["catalog"],
                   dependencies=[Depends(require_admin)])
app.include_router(plugin_router, prefix="/api/v1", tags=["plugins"],
                   dependencies=[Depends(require_admin)])
app.include_router(source_router, prefix="/api/v1", tags=["source-profiles"],
                   dependencies=[Depends(require_admin)])
app.include_router(task_router, prefix="/api/v1", tags=["tasks"],
                   dependencies=[Depends(require_admin)])
app.include_router(schedule_router, prefix="/api/v1", tags=["schedules"],
                   dependencies=[Depends(require_admin)])
app.include_router(merge_router, prefix="/api/v1", tags=["merge"],
                   dependencies=[Depends(require_admin)])
app.include_router(quality_router, prefix="/api/v1", tags=["quality"],
                   dependencies=[Depends(require_admin)])
app.include_router(search_router, prefix="/api/v1", tags=["search"],
                   dependencies=[Depends(require_admin)])
app.include_router(personal_router, prefix="/api/v1", tags=["personal"],
                   dependencies=[Depends(require_admin)])
app.include_router(enrichment_router, prefix="/api/v1", tags=["enrichment"],
                   dependencies=[Depends(require_admin)])
app.include_router(system_router, prefix="/api/v1", tags=["system-admin"])


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError):
    # Default validation errors may include the full submitted value (password,
    # notes or configuration). Keep the response independent of untrusted input.
    return JSONResponse({"detail": "Request validation failed; check required fields and limits"},
                        status_code=422, headers={"Cache-Control": "no-store"})


@app.middleware("http")
async def protect_local_writes(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")
        host = request.headers.get("host", "")
        origins = {"https://" + host}
        if not policy.secure_cookie:
            origins.add("http://" + host)
        if origin and origin not in origins:
            return JSONResponse({"detail": "Cross-origin write rejected"}, status_code=403, headers={"Cache-Control": "no-store"})
        if request.method in {"POST", "PUT", "PATCH"} and not request.url.path.endswith(("/restore", "/logout", "/revoke-sessions")):
            media = request.headers.get("content-type", "").split(";")[0].strip().lower()
            if media not in {"application/json", "text/csv"}:
                return JSONResponse({"detail": "Unsupported content type"}, status_code=415, headers={"Cache-Control": "no-store"})
    response = await call_next(request)
    if request.url.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'no-store'
    return response
