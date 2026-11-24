import os
from pathlib import Path
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import BASE_DIR, UPLOADS_DIR
from app.database import init_db
from app.auth import verify_teacher_credentials, create_session_token, get_current_teacher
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
    return templates.TemplateResponse(request=request, name="index.html")

@app.get("/speaking", response_class=HTMLResponse)
async def speaking_page(request: Request):
    return templates.TemplateResponse(request=request, name="speaking.html")

@app.get("/writing", response_class=HTMLResponse)
async def writing_page(request: Request):
    return templates.TemplateResponse(request=request, name="writing.html")

@app.get("/report", response_class=HTMLResponse)
async def report_page(request: Request, session_id: int = 1):
    return templates.TemplateResponse(request=request, name="report.html", context={"session_id": session_id})

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    return templates.TemplateResponse(request=request, name="dashboard.html")

# TEACHER AUTHENTICATION ROUTES
@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, next: str = "/admin", error: str = None):
    # If already logged in, redirect directly to admin
    if get_current_teacher(request):
        return RedirectResponse(url=next, status_code=303)
    return templates.TemplateResponse(request=request, name="login.html", context={"next_url": next, "error": error})

@app.post("/login")
async def handle_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    next: str = Form("/admin")
):
    if verify_teacher_credentials(email, password):
        token = create_session_token(email)
        response = RedirectResponse(url=next, status_code=303)
        response.set_cookie(
            key="teacher_session",
            value=token,
            max_age=7 * 86400, # 7 days
            httponly=True,
            samesite="lax"
        )
        return response
    else:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "next_url": next,
                "error": "Identifiants invalides. Veuillez utiliser l'adresse gagan@bonjouravecgagan.com (ou admin) et le mot de passe gagan123."
            }
        )

@app.get("/logout")
async def handle_logout():
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie("teacher_session")
    return response

# PROTECTED TEACHER ADMIN SPACE
@app.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    teacher = get_current_teacher(request)
    if not teacher:
        # Redirect unauthenticated users to login page
        return RedirectResponse(url="/login?next=/admin", status_code=303)
    return templates.TemplateResponse(request=request, name="admin.html", context={"teacher_email": teacher})
