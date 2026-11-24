import os
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import BASE_DIR, UPLOADS_DIR
from app.database import init_db
from app.routes.api_topics import router as topics_router
from app.routes.api_speaking import router as speaking_router
from app.routes.api_writing import router as writing_router
from app.routes.api_students import router as students_router
from app.routes.api_admin import router as admin_router

app = FastAPI(
    title="Bonjour avec Gagan - TCF Canada Platform",
    description="AI-Powered TCF Canada Speaking and Writing Preparation Platform",
    version="1.0.0"
)

# Initialize database schema and initial data
@app.on_event("startup")
def on_startup():
    init_db()

# Mount Static Files & Uploads
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "app" / "static")), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

# Templates
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))

# Include API Routers
app.include_router(topics_router)
app.include_router(speaking_router)
app.include_router(writing_router)
app.include_router(students_router)
app.include_router(admin_router)

# HTML Page Routes
@app.get("/", response_class=HTMLResponse)
async def home_page(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/speaking", response_class=HTMLResponse)
async def speaking_page(request: Request):
    return templates.TemplateResponse("speaking.html", {"request": request})

@app.get("/writing", response_class=HTMLResponse)
async def writing_page(request: Request):
    return templates.TemplateResponse("writing.html", {"request": request})

@app.get("/report", response_class=HTMLResponse)
async def report_page(request: Request, session_id: int = 1):
    return templates.TemplateResponse("report.html", {"request": request, "session_id": session_id})

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    return templates.TemplateResponse("admin.html", {"request": request})
