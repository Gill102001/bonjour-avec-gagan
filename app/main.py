import os
from pathlib import Path
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import BASE_DIR, UPLOADS_DIR
from app.database import init_db
from app.auth import (
    authenticate_user,
    register_student,
    create_user_token,
    get_current_user,
    was_session_replaced,
    clear_user_session
)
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

@app.on_event("startup")
def on_startup():
    init_db()

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "app" / "static")), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))

app.include_router(topics_router)
app.include_router(speaking_router)
app.include_router(writing_router)
app.include_router(students_router)
app.include_router(admin_router)


def _safe_next(next_path: str) -> str:
    if not next_path or not next_path.startswith("/") or next_path.startswith("//"):
        return "/"
    return next_path


def _require_login_redirect(request: Request, next_path: str):
    safe = _safe_next(next_path)
    if was_session_replaced(request):
        return RedirectResponse(url=f"/login?reason=device&next={safe}", status_code=303)
    return RedirectResponse(url=f"/login?next={safe}", status_code=303)


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "Bonjour avec Gagan"}


# AUTHENTICATION ROUTES (Login & Student Account Creation)
@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, next: str = "/", error: str = None, reason: str = None, tab: str = "login"):
    user = get_current_user(request)
    if user:
        dest = "/admin" if user["role"] == "teacher_admin" else "/"
        return RedirectResponse(url=dest, status_code=303)

    if reason == "device" and not error:
        error = "Déconnecté : ce compte a été ouvert sur un autre appareil (1 appareil autorisé à la fois). / Logged out: your account was signed in on another device."

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"next_url": _safe_next(next), "error": error, "active_tab": tab, "current_user": None}
    )


@app.post("/login")
async def handle_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    next: str = Form("/")
):
    safe_next = _safe_next(next)
    user = authenticate_user(email, password)
    if user:
        token = create_user_token(user["id"], user["email"], user["role"], user["active_session_id"])
        dest = "/admin" if (user["role"] == "teacher_admin" and safe_next in ["/", ""]) else safe_next
        response = RedirectResponse(url=dest, status_code=303)
        response.set_cookie(
            key="auth_session",
            value=token,
            max_age=7 * 86400,
            httponly=True,
            samesite="lax"
        )
        return response

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "next_url": next,
            "active_tab": "login",
            "current_user": None,
            "error": "Courriel ou mot de passe incorrect. / Invalid email or password."
        }
    )


@app.post("/register")
async def handle_register(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    target_nclc: int = Form(7)
):
    ok, msg, user = register_student(name, email, password, target_nclc)
    if not ok or not user:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "next_url": "/",
                "active_tab": "register",
                "current_user": None,
                "error": msg
            }
        )

    token = create_user_token(user["id"], user["email"], user["role"], user["active_session_id"])
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(
        key="auth_session",
        value=token,
        max_age=7 * 86400,
        httponly=True,
        samesite="lax"
    )
    return response


@app.get("/logout")
async def handle_logout(request: Request):
    user = get_current_user(request)
    if user:
        clear_user_session(user["id"])
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie("auth_session")
    return response


# PROTECTED HTML PAGE ROUTES (Login required on site open)
@app.get("/", response_class=HTMLResponse)
async def home_page(request: Request):
    user = get_current_user(request)
    if not user:
        return _require_login_redirect(request, "/")
    return templates.TemplateResponse(request=request, name="index.html", context={"current_user": user})


@app.get("/speaking", response_class=HTMLResponse)
async def speaking_page(request: Request):
    user = get_current_user(request)
    if not user:
        return _require_login_redirect(request, "/speaking")
    return templates.TemplateResponse(request=request, name="speaking.html", context={"current_user": user})


@app.get("/writing", response_class=HTMLResponse)
async def writing_page(request: Request):
    user = get_current_user(request)
    if not user:
        return _require_login_redirect(request, "/writing")
    return templates.TemplateResponse(request=request, name="writing.html", context={"current_user": user})


@app.get("/report", response_class=HTMLResponse)
async def report_page(request: Request, session_id: int = 1):
    user = get_current_user(request)
    if not user:
        return _require_login_redirect(request, f"/report?session_id={session_id}")
    return templates.TemplateResponse(request=request, name="report.html", context={"session_id": session_id, "current_user": user})


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    user = get_current_user(request)
    if not user:
        return _require_login_redirect(request, "/dashboard")
    return templates.TemplateResponse(request=request, name="dashboard.html", context={"current_user": user})


@app.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    user = get_current_user(request)
    if not user:
        return _require_login_redirect(request, "/admin")
    if user["role"] != "teacher_admin":
        return RedirectResponse(url="/dashboard", status_code=303)
    return templates.TemplateResponse(request=request, name="admin.html", context={"current_user": user})
