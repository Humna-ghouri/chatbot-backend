"""
backend/routes/auth_routes.py
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
from datetime import datetime, timedelta
import secrets
import random
import string
import jwt
import os

from backend.database import db
from backend.services.email_service import send_verification_email, send_otp_email
from backend.utils.password import hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

JWT_SECRET    = os.getenv("JWT_SECRET", "CHANGE_THIS_SECRET")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 24 * 7   # 7 days

# In-memory OTP store for password reset { email: {otp, expires, verified} }
otp_store: dict[str, dict] = {}


# ─── Helpers ─────────────────────────────────────────────────────────────────

def create_token(email: str, full_name: str) -> str:
    return jwt.encode(
        {"sub": email, "name": full_name,
         "exp": datetime.utcnow() + timedelta(hours=JWT_EXPIRE_HOURS)},
        JWT_SECRET, algorithm=JWT_ALGORITHM
    )

def generate_otp() -> str:
    return "".join(random.choices(string.digits, k=6))


# ─── Models ──────────────────────────────────────────────────────────────────

class SignupRequest(BaseModel):
    full_name: str
    email:     EmailStr
    password:  str

class LoginRequest(BaseModel):
    email:    EmailStr
    password: str

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class VerifyOtpRequest(BaseModel):
    email: EmailStr
    otp:   str

class ResetPasswordRequest(BaseModel):
    email:        EmailStr
    new_password: str


# ─── SIGNUP ──────────────────────────────────────────────────────────────────

@router.post("/signup")
async def signup(data: SignupRequest):
    if not data.full_name.strip() or len(data.full_name.strip()) < 2:
        raise HTTPException(400, "Full name must be at least 2 characters.")
    if len(data.password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters.")

    existing = await db.users.find_one({"email": data.email})
    if existing:
        raise HTTPException(400, "An account with this email already exists.")

    # Generate verification token (stored in DB — survives server restarts)
    verification_token   = secrets.token_urlsafe(32)
    verification_expires = datetime.utcnow() + timedelta(hours=24)
    frontend_url         = os.getenv("FRONTEND_URL", "http://localhost:3000")
    verification_link    = f"{frontend_url}/verify-email?token={verification_token}"

    user_doc = {
        "full_name":            data.full_name.strip(),
        "email":                data.email,
        "password_hash":        hash_password(data.password),
        # ✅ New fields
        "is_verified":          False,
        "is_active":            False,
        "is_deleted":           False,
        # Verification
        "verification_token":   verification_token,
        "verification_expires": verification_expires,
        # Meta
        "created_at":           datetime.utcnow(),
        "last_login":           None,
    }
    await db.users.insert_one(user_doc)

    # Send verification email
    sent = send_verification_email(data.email, verification_link, data.full_name.strip())
    if not sent:
        # Delete user if email fails so they can try again
        await db.users.delete_one({"email": data.email})
        raise HTTPException(500, "Failed to send verification email. Please try again.")

    return {
        "success":              True,
        "requires_verification": True,
        "message":              "Account created! Please check your email to verify your account.",
    }


# ─── VERIFY EMAIL ─────────────────────────────────────────────────────────────

@router.get("/verify-email")
async def verify_email(token: str):
    user = await db.users.find_one({"verification_token": token})

    if not user:
        raise HTTPException(400, "Invalid or expired verification link.")

    if user.get("is_verified"):
        raise HTTPException(400, "This account is already verified. Please sign in.")

    expires = user.get("verification_expires")
    if expires and datetime.utcnow() > expires:
        # Clean up expired token
        await db.users.update_one(
            {"_id": user["_id"]},
            {"$unset": {"verification_token": "", "verification_expires": ""}}
        )
        raise HTTPException(400, "Verification link has expired. Please sign up again.")

    # ✅ Activate account
    await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {
            "is_verified":  True,
            "is_active":    True,
            "verified_at":  datetime.utcnow(),
        },
        "$unset": {
            "verification_token":   "",
            "verification_expires": "",
        }}
    )

    # Return JWT so frontend can auto-login after verification
    token_jwt = create_token(user["email"], user["full_name"])

    return {
        "success":      True,
        "message":      "Email verified successfully! You can now sign in.",
        "access_token": token_jwt,
        "token_type":   "bearer",
        "user": {
            "email":     user["email"],
            "full_name": user["full_name"],
        },
    }


# ─── LOGIN ────────────────────────────────────────────────────────────────────

@router.post("/login")
async def login(data: LoginRequest):
    user = await db.users.find_one({"email": data.email})

    # Same error for wrong email or wrong password (security)
    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(401, "Invalid email or password.")

    # ✅ Check if soft-deleted
    if user.get("is_deleted"):
        raise HTTPException(403, "This account has been deactivated. Please contact support.")

    # ✅ Check email verification
    if not user.get("is_verified"):
        raise HTTPException(403, "Please verify your email before signing in. Check your inbox.")

    await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {"last_login": datetime.utcnow()}}
    )

    return {
        "success":      True,
        "message":      "Login successful.",
        "access_token": create_token(user["email"], user["full_name"]),
        "token_type":   "bearer",
        "user": {
            "email":     user["email"],
            "full_name": user["full_name"],
        },
    }


# ─── FORGOT PASSWORD — Send OTP ───────────────────────────────────────────────

@router.post("/forgot-password")
async def forgot_password(data: ForgotPasswordRequest):
    user = await db.users.find_one({"email": data.email})

    if user and user.get("is_verified") and not user.get("is_deleted"):
        code = generate_otp()
        otp_store[data.email] = {
            "otp":      code,
            "expires":  (datetime.utcnow() + timedelta(minutes=10)).timestamp(),
            "verified": False,
        }
        sent = send_otp_email(data.email, code, user.get("full_name", "User"))
        if not sent:
            del otp_store[data.email]
            raise HTTPException(500, "Failed to send OTP. Please try again later.")

    # Always return success — don't reveal whether email exists
    return {"success": True, "message": "If this email is registered, an OTP has been sent."}


# ─── VERIFY OTP ───────────────────────────────────────────────────────────────

@router.post("/verify-otp")
async def verify_otp(data: VerifyOtpRequest):
    record = otp_store.get(data.email)

    if not record:
        raise HTTPException(400, "No OTP request found. Please request a new one.")
    if record["expires"] < datetime.utcnow().timestamp():
        otp_store.pop(data.email, None)
        raise HTTPException(400, "OTP has expired. Please request a new one.")
    if record["otp"] != data.otp:
        raise HTTPException(400, "Incorrect OTP. Please check and try again.")

    otp_store[data.email]["verified"] = True
    return {"success": True, "message": "OTP verified. You can now set your new password."}


# ─── RESET PASSWORD ───────────────────────────────────────────────────────────

@router.post("/reset-password")
async def reset_password(data: ResetPasswordRequest):
    record = otp_store.get(data.email)

    if not record or not record.get("verified"):
        raise HTTPException(400, "Please verify your OTP first.")
    if len(data.new_password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters.")

    result = await db.users.update_one(
        {"email": data.email},
        {"$set": {"password_hash": hash_password(data.new_password)}}
    )
    if result.matched_count == 0:
        raise HTTPException(404, "Account not found.")

    otp_store.pop(data.email, None)
    return {"success": True, "message": "Password reset successfully. You can now sign in."}