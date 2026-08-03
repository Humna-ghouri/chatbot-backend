"""
Authentication Routes - FIXED Version
Signup, Login, Email Verification, Password Reset
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import secrets
from datetime import datetime, timedelta
from typing import Optional
from backend.models.user_model import UserDB, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

# In-memory token storage (TODO: Use Redis for production)
verification_tokens = {}


# ==================== Models ====================

class SignupRequest(BaseModel):
    full_name: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class VerifyEmailRequest(BaseModel):
    token: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    password: str


# ==================== Signup ====================

@router.post("/signup")
async def signup(data: SignupRequest):
    """Handle user signup with MongoDB."""
    try:
        print(f"\n{'='*60}")
        print(f"📝 SIGNUP REQUEST")
        print(f"Name: {data.full_name}")
        print(f"Email: {data.email}")
        print(f"{'='*60}\n")

        # Validate
        if not data.full_name.strip():
            raise HTTPException(status_code=400, detail="Full name is required")

        if not data.email or "@" not in data.email:
            raise HTTPException(status_code=400, detail="Valid email is required")

        if len(data.password) < 8:
            raise HTTPException(status_code=400, detail="Password must be at least 8 characters")

        # Check if exists
        if UserDB.user_exists(data.email):
            print(f"❌ User already exists: {data.email}")
            raise HTTPException(status_code=400, detail="Email already registered")

        print(f"✅ Email not in database, creating user...")

        # Create user (password hashing happens inside)
        user = UserDB.create_user(data.email, data.full_name, data.password)
        
        if not user:
            print(f"❌ Failed to create user")
            raise HTTPException(status_code=500, detail="Failed to create user")

        print(f"✅ User created successfully: {user.id}")

        # Auto-verify for testing (remove in production)
        UserDB.verify_user(data.email)
        print(f"✅ User auto-verified for testing")

        # Generate verification token (still create for security)
        verification_token = secrets.token_urlsafe(32)
        verification_link = f"http://localhost:3000/verify-email?token={verification_token}"

        # Store token (24 hour expiry)
        verification_tokens[verification_token] = {
            "email": data.email,
            "full_name": data.full_name,
            "expires": (datetime.now() + timedelta(hours=24)).timestamp(),
            "type": "verify",
        }

        print(f"✅ Verification token created: {verification_token[:20]}...")
        print(f"✅ SIGNUP SUCCESSFUL\n")

        return {
            "success": True,
            "message": "Signup successful! You can now login.",
            "requires_verification": False,  # Auto-verified for testing
            "email": data.email,
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Signup error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Signup failed: {str(e)}")


# ==================== Email Verification ====================

@router.post("/verify-email")
async def verify_email(data: VerifyEmailRequest):
    """Verify email token and activate account."""
    try:
        print(f"\n{'='*60}")
        print(f"📧 EMAIL VERIFICATION")
        print(f"Token: {data.token[:20]}...")
        print(f"{'='*60}\n")

        # Check token exists
        if data.token not in verification_tokens:
            print(f"❌ Token not found")
            raise HTTPException(status_code=400, detail="Invalid verification token")

        token_data = verification_tokens[data.token]

        # Check if expired
        if token_data["expires"] < datetime.now().timestamp():
            del verification_tokens[data.token]
            print(f"❌ Token expired")
            raise HTTPException(status_code=400, detail="Verification token has expired")

        # Verify user in MongoDB
        success = UserDB.verify_user(token_data["email"])
        if not success:
            print(f"❌ Failed to verify user in database")
            raise HTTPException(status_code=500, detail="Failed to verify user")

        print(f"✅ User verified: {token_data['email']}")

        # Clean up token
        del verification_tokens[data.token]

        # Return auto-login token
        print(f"✅ EMAIL VERIFICATION SUCCESSFUL\n")

        return {
            "success": True,
            "message": "Email verified! You are now logged in.",
            "access_token": "token_" + token_data["email"][:10],
            "token_type": "bearer",
            "user": {
                "email": token_data["email"],
                "full_name": token_data["full_name"],
                "verified": True,
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Email verification error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Verification failed")


# ==================== Login ====================

@router.post("/login")
async def login(data: LoginRequest):
    """Handle user login with MongoDB."""
    try:
        print(f"\n{'='*60}")
        print(f"🔐 LOGIN REQUEST")
        print(f"Email: {data.email}")
        print(f"{'='*60}\n")

        if not data.email or not data.password:
            raise HTTPException(status_code=400, detail="Email and password required")

        # Query user
        print(f"🔍 Looking up user: {data.email}")
        user = UserDB.get_user_by_email(data.email)
        
        if not user:
            print(f"❌ User not found: {data.email}")
            raise HTTPException(status_code=401, detail="Invalid email or password")

        print(f"✅ User found: {user.email}")

        # Verify password
        print(f"🔑 Verifying password...")
        if not verify_password(data.password, user.password_hash):
            print(f"❌ Password incorrect")
            raise HTTPException(status_code=401, detail="Invalid email or password")

        print(f"✅ Password correct")

        # Check verified
        if not user.verified:
            print(f"⚠️  User not verified yet")
            raise HTTPException(
                status_code=401,
                detail="Please verify your email first. Check your inbox for the verification link.",
            )

        print(f"✅ User verified")

        # Update last login
        UserDB.update_last_login(data.email)
        print(f"✅ Last login updated")

        print(f"✅ LOGIN SUCCESSFUL\n")

        return {
            "success": True,
            "access_token": "token_" + data.email[:10],
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name,
                "verified": user.verified,
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Login error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Login failed")


# ==================== Forgot Password ====================

@router.post("/forgot-password")
async def forgot_password(data: ForgotPasswordRequest):
    """Handle password reset request."""
    try:
        print(f"\n{'='*60}")
        print(f"🔐 FORGOT PASSWORD REQUEST")
        print(f"Email: {data.email}")
        print(f"{'='*60}\n")

        if not data.email:
            raise HTTPException(status_code=400, detail="Email is required")

        # Check if exists
        if not UserDB.user_exists(data.email):
            print(f"❌ User not found: {data.email}")
            return {
                "success": True,
                "message": "If an account with that email exists, a password reset link has been sent.",
            }

        # Generate reset token
        reset_token = secrets.token_urlsafe(32)
        reset_link = f"http://localhost:3000/reset-password?token={reset_token}"

        # Store token (1 hour expiry)
        verification_tokens[reset_token] = {
            "email": data.email,
            "expires": (datetime.now() + timedelta(hours=1)).timestamp(),
            "type": "reset",
        }

        print(f"✅ Reset token generated: {reset_token[:20]}...")
        print(f"🔗 Link: {reset_link}\n")

        return {
            "success": True,
            "message": "If an account with that email exists, a password reset link has been sent.",
        }

    except Exception as e:
        print(f"Forgot password error: {e}")
        return {
            "success": True,
            "message": "If an account with that email exists, a password reset link has been sent.",
        }


# ==================== Reset Password ====================

@router.post("/reset-password")
async def reset_password(data: ResetPasswordRequest):
    """Handle password reset."""
    try:
        print(f"\n{'='*60}")
        print(f"🔐 RESET PASSWORD REQUEST")
        print(f"{'='*60}\n")

        # Check token
        if data.token not in verification_tokens:
            print(f"❌ Token not found")
            raise HTTPException(status_code=400, detail="Invalid reset token")

        token_data = verification_tokens[data.token]

        # Check type
        if token_data.get("type") != "reset":
            print(f"❌ Wrong token type")
            raise HTTPException(status_code=400, detail="Invalid token type")

        # Check expiration
        if token_data["expires"] < datetime.now().timestamp():
            del verification_tokens[data.token]
            print(f"❌ Token expired")
            raise HTTPException(status_code=400, detail="Reset token has expired")

        # Validate password
        if len(data.password) < 8:
            raise HTTPException(status_code=400, detail="Password must be at least 8 characters")

        # Update password
        success = UserDB.update_password(token_data["email"], data.password)
        if not success:
            print(f"❌ Failed to update password")
            raise HTTPException(status_code=500, detail="Failed to update password")

        print(f"✅ Password reset for: {token_data['email']}")

        # Clean up
        del verification_tokens[data.token]

        print(f"✅ PASSWORD RESET SUCCESSFUL\n")

        return {
            "success": True,
            "message": "Password has been reset successfully! You can now login with your new password.",
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Reset password error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Password reset failed")


# ==================== Verify Token ====================

@router.get("/verify-token")
async def verify_token(token: str):
    """Check if verification token is valid"""
    try:
        if token not in verification_tokens:
            raise HTTPException(status_code=400, detail="Invalid token")

        token_data = verification_tokens[token]

        if token_data["expires"] < datetime.now().timestamp():
            del verification_tokens[token]
            raise HTTPException(status_code=400, detail="Token has expired")

        return {
            "valid": True,
            "type": token_data["type"],
            "email": token_data["email"],
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Token verification failed")