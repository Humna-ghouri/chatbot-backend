"""
Simple Email Service using SMTP (Gmail)
File location: backend/services/email_service.py

NOTE: For Gmail, SMTP_PASSWORD must be a 16-character "App Password"
(Google Account -> Security -> 2-Step Verification -> App Passwords),
NOT your normal Gmail login password.
"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", SMTP_USER)
SENDER_NAME = os.getenv("SENDER_NAME", "Orion AI")


def _send_email(to_email: str, subject: str, html_body: str) -> bool:
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{SENDER_NAME} <{SENDER_EMAIL}>"
        msg["To"] = to_email
        msg.attach(MIMEText(html_body, "html"))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SENDER_EMAIL, to_email, msg.as_string())

        return True
    except Exception as e:
        print(f"❌ Email send error: {e}")
        return False


def send_verification_email(to_email: str, verification_link: str) -> bool:
    subject = "Verify your Orion AI account"
    html = f"""
    <div style="font-family: Arial, sans-serif;">
        <h2>Welcome to Orion AI 🚀</h2>
        <p>Please verify your email by clicking the button below:</p>
        <a href="{verification_link}"
           style="background:#4F46E5;color:white;padding:10px 20px;
                  text-decoration:none;border-radius:6px;">
           Verify Email
        </a>
        <p>This link expires in 24 hours.</p>
    </div>
    """
    return _send_email(to_email, subject, html)


def send_password_reset_email(to_email: str, reset_link: str) -> bool:
    subject = "Reset your Orion AI password"
    html = f"""
    <div style="font-family: Arial, sans-serif;">
        <h2>Password Reset Request</h2>
        <p>Click the button below to reset your password:</p>
        <a href="{reset_link}"
           style="background:#4F46E5;color:white;padding:10px 20px;
                  text-decoration:none;border-radius:6px;">
           Reset Password
        </a>
        <p>This link expires in 1 hour. If you didn't request this, ignore this email.</p>
    </div>
    """
    return _send_email(to_email, subject, html)