import hashlib
import hmac
import time
import uuid
from typing import Optional, Dict, Any, Tuple
from fastapi import Request
from app.database import get_db

SECRET_KEY = "bonjour-avec-gagan-secure-auth-secret-key-2026"

def hash_password(password: str) -> str:
    """Returns SHA-256 hash with secret salt."""
    salt = "gagan_tcf_salt"
    return hashlib.sha256(f"{salt}_{password}".encode("utf-8")).hexdigest()

def create_user_token(user_id: int, email: str, role: str, session_id: str) -> str:
    """Creates a signed session token bound to a specific active_session_id (single-device enforcement)."""
    ts = int(time.time())
    data = f"{user_id}|{email}|{role}|{session_id}|{ts}"
    signature = hmac.new(SECRET_KEY.encode(), data.encode(), hashlib.sha256).hexdigest()
    return f"{data}|{signature}"

def verify_user_token(token: Optional[str]) -> Optional[Dict[str, Any]]:
    """Verifies token signature & checks DB active_session_id for single-device login."""
    if not token or "|" not in token:
        return None
    try:
        parts = token.split("|")
        if len(parts) != 6:
            return None
        user_id_str, email, role, session_id, ts_str, signature = parts
        data = f"{user_id_str}|{email}|{role}|{session_id}|{ts_str}"
        expected = hmac.new(SECRET_KEY.encode(), data.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None

        ts = int(ts_str)
        if time.time() - ts > 7 * 86400:
            return None

        # Single-device check against database
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, email, role, target_nclc, current_level, active_session_id, teacher_feedback FROM users WHERE id = ?", (int(user_id_str),))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        user = dict(row)
        # If active_session_id in DB does not match this cookie's session_id, another device logged in!
        if user.get("active_session_id") != session_id:
            return {"_session_replaced": True}

        return user
    except Exception:
        return None

def get_current_user(request: Request) -> Optional[Dict[str, Any]]:
    """Returns authenticated user dict, or None if not logged in or kicked out by another device."""
    token = request.cookies.get("auth_session")
    res = verify_user_token(token)
    if not res or res.get("_session_replaced"):
        return None
    return res

def was_session_replaced(request: Request) -> bool:
    """Checks if the user's session was invalidated because they logged in on another device."""
    token = request.cookies.get("auth_session")
    res = verify_user_token(token)
    return bool(res and res.get("_session_replaced"))

def is_strong_password(password: str) -> Tuple[bool, str]:
    """Validates password has >=6 chars, 1 uppercase, 1 digit, and 1 special character (@#$!%*?&)."""
    if len(password) < 6:
        return False, "Le mot de passe doit contenir au moins 6 caractères. / Password must be at least 6 characters."
    if not any(c.isupper() for c in password):
        return False, "Le mot de passe doit contenir au moins une majuscule (A-Z). / Password must include at least 1 uppercase letter."
    if not any(c.isdigit() for c in password):
        return False, "Le mot de passe doit contenir au moins un chiffre (0-9). / Password must include at least 1 number."
    if not any(c in "@#$!%*?&._-" for c in password):
        return False, "Le mot de passe doit contenir au moins un caractère spécial (@, #, $, !, etc.). / Password must include at least 1 special symbol (@, #, $, !, etc.)."
    return True, ""

def register_student(name: str, email: str, password: str, target_nclc: int = 7) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Creates a new student account and logs them in with a single-device session_id."""
    cleaned_name = name.strip()
    cleaned_email = email.strip().lower()
    if not cleaned_name or not cleaned_email:
        return False, "Veuillez remplir tous les champs. / Please fill in all fields.", None

    ok_pw, pw_msg = is_strong_password(password)
    if not ok_pw:
        return False, pw_msg, None

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE LOWER(email) = ?", (cleaned_email,))
    if cursor.fetchone():
        conn.close()
        return False, "Un compte existe déjà avec ce courriel. / An account already exists with this email.", None

    session_id = uuid.uuid4().hex
    pw_hash = hash_password(password)
    cursor.execute("""
    INSERT INTO users (name, email, password_hash, role, target_nclc, current_level, active_session_id)
    VALUES (?, ?, ?, 'student', ?, 'B1', ?)
    """, (cleaned_name, cleaned_email, pw_hash, target_nclc, session_id))
    user_id = cursor.lastrowid
    conn.commit()
    cursor.execute("SELECT id, name, email, role, target_nclc, current_level, active_session_id FROM users WHERE id = ?", (user_id,))
    user = dict(cursor.fetchone())
    conn.close()
    return True, "Compte créé avec succès !", user

def authenticate_user(email_or_user: str, password: str) -> Optional[Dict[str, Any]]:
    """Authenticates student or admin, generates a new active_session_id (logging out any other device)."""
    cleaned = email_or_user.strip().lower()
    if cleaned in ["admin", "gagan"]:
        cleaned = "gagan@bonjouravecgagan.com"

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE LOWER(email) = ?", (cleaned,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        return None

    user = dict(row)
    valid = False

    if user["role"] == "teacher_admin":
        if user.get("password_hash"):
            valid = (user["password_hash"] == hash_password(password))
        else:
            valid = (password == "Gagan@2026")
    else:
        if user.get("password_hash") and user["password_hash"] == hash_password(password):
            valid = True

    if not valid:
        conn.close()
        return None

    # Overwrite active_session_id to enforce ONE active device per account
    new_session_id = uuid.uuid4().hex
    cursor.execute("UPDATE users SET active_session_id = ? WHERE id = ?", (new_session_id, user["id"]))
    conn.commit()
    conn.close()

    user["active_session_id"] = new_session_id
    return user

def change_user_password(user_id: int, current_password: str, new_password: str) -> Tuple[bool, str]:
    """Verifies current password, validates strength of new password, and updates hash."""
    ok_pw, pw_msg = is_strong_password(new_password)
    if not ok_pw:
        return False, pw_msg

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, role, password_hash FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return False, "Utilisateur introuvable. / User not found."

    stored_hash = row["password_hash"]
    if stored_hash:
        matches = (stored_hash == hash_password(current_password))
    elif row["role"] == "teacher_admin":
        matches = (current_password == "Gagan@2026")
    else:
        matches = False

    if not matches:
        conn.close()
        return False, "Mot de passe actuel incorrect. / Current password is incorrect."

    cursor.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new_password), user_id))
    conn.commit()
    conn.close()
    return True, "Mot de passe mis à jour avec succès ! / Password updated successfully!"

def clear_user_session(user_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET active_session_id = NULL WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
