from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config.config import config
from app.modules.auth.routes import router as auth_router
from app.modules.problems.routes import router as problems_router
from app.shared.errors.handlers import register_exception_handlers

app = FastAPI(
    title="CodeBox API",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(config.cors_origins),
    allow_credentials=config.cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def validate_mutating_request_origin(request: Request, call_next):
    origin = request.headers.get("origin")
    if (
        request.method in {"POST", "PUT", "PATCH", "DELETE"}
        and origin
        and origin not in config.cors_origins
    ):
        return JSONResponse(
            status_code=403,
            content={
                "success": False,
                "code": "ORIGIN_NOT_ALLOWED",
                "message": "Request origin is not allowed.",
            },
        )

    return await call_next(request)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"message": "Codebox server is running"}


app.include_router(auth_router, prefix="/api/auth")
app.include_router(problems_router, prefix="/api/problems")
register_exception_handlers(app)
