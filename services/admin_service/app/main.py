from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.routes import dashboard, clinics, admins, reports, settings, feedbacks

app = FastAPI(title="DermaCare Admin Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router)
app.include_router(clinics.router)
app.include_router(admins.router)
app.include_router(reports.router)
app.include_router(settings.router)
app.include_router(feedbacks.router)


@app.exception_handler(Exception)
async def global_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"success": False, "error": {"code": "INTERNAL", "message": str(exc)}},
    )


@app.get("/health")
async def health():
    return {"status": "ok", "service": "admin"}
