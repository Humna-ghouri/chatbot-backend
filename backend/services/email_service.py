import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv

load_dotenv()

SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER", "your_email@gmail.com")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "your_app_password")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "your_email@gmail.com")
SENDER_NAME = os.getenv("SENDER_NAME", "Orion AI")


def send_verification_email(
    to_email: str, verification_link: str, user_name: str = "User"
):
    """Send verification email using Gmail SMTP"""
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "Verify Your Orion AI Account ✨"
        msg["From"] = f"{SENDER_NAME} <{SENDER_EMAIL}>"
        msg["To"] = to_email

        html = f"""
        <html style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;">
            <body style="background: linear-gradient(135deg, #0a0a0f 0%, #1a0a2e 100%); margin: 0; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background: rgba(255, 255, 255, 0.05); backdrop-filter: blur(10px); border: 1px solid rgba(100, 200, 255, 0.2); border-radius: 16px; padding: 40px; color: white;">
                    
                    <div style="text-align: center; margin-bottom: 30px;">
                        <h1 style="font-size: 32px; margin: 0; background: linear-gradient(135deg, #64c8ff 0%, #9370db 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;">Orion AI</h1>
                    </div>

                    <h2 style="font-size: 24px; color: #64c8ff; margin: 0 0 16px 0;">Welcome to Orion! 🚀</h2>
                    
                    <p style="font-size: 14px; color: rgba(255, 255, 255, 0.8); line-height: 1.6; margin: 0 0 20px 0;">
                        Thank you for joining Orion AI. To complete your signup and activate your account, please verify your email by clicking the button below.
                    </p>

                    <div style="text-align: center; margin: 30px 0;">
                        <a href="{verification_link}" style="
                            display: inline-block;
                            background: linear-gradient(135deg, #64c8ff 0%, #9370db 100%);
                            color: white;
                            padding: 14px 32px;
                            border-radius: 10px;
                            text-decoration: none;
                            font-weight: bold;
                            font-size: 14px;
                            border: none;
                            cursor: pointer;
                            box-shadow: 0 8px 24px rgba(100, 200, 255, 0.3);
                        ">Verify Email Address</a>
                    </div>

                    <p style="font-size: 12px; color: rgba(255, 255, 255, 0.6); line-height: 1.6; margin: 20px 0;">
                        Or copy and paste this link in your browser:<br>
                        <code style="background: rgba(0, 0, 0, 0.3); padding: 8px; border-radius: 6px; word-break: break-all; font-size: 11px; color: #64c8ff;">{verification_link}</code>
                    </p>

                    <hr style="border: none; border-top: 1px solid rgba(100, 200, 255, 0.2); margin: 30px 0;">

                    <div style="background: rgba(100, 200, 255, 0.1); border-left: 3px solid rgba(100, 200, 255, 0.5); padding: 12px; border-radius: 6px; margin-bottom: 20px;">
                        <p style="font-size: 12px; color: rgba(255, 255, 255, 0.7); margin: 0;">
                            ⏰ <strong>This link expires in 24 hours.</strong> If you didn't create this account, please ignore this email.
                        </p>
                    </div>

                    <p style="font-size: 12px; color: rgba(255, 255, 255, 0.5); margin: 0;">
                        © 2024 Orion AI. All rights reserved.<br>
                        This is an automated message, please don't reply to this email.
                    </p>
                </div>
            </body>
        </html>
        """

        msg.attach(MIMEText(html, "html"))

        # Send email via Gmail SMTP
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SENDER_EMAIL, to_email, msg.as_string())

        print(f"✅ Verification email sent to {to_email}")
        return True
    except Exception as e:
        print(f"❌ Email error: {e}")
        return False


def send_password_reset_email(to_email: str, reset_link: str, user_name: str = "User"):
    """Send password reset email"""
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "Reset Your Orion AI Password 🔐"
        msg["From"] = f"{SENDER_NAME} <{SENDER_EMAIL}>"
        msg["To"] = to_email

        html = f"""
        <html style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;">
            <body style="background: linear-gradient(135deg, #0a0a0f 0%, #1a0a2e 100%); margin: 0; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background: rgba(255, 255, 255, 0.05); backdrop-filter: blur(10px); border: 1px solid rgba(100, 200, 255, 0.2); border-radius: 16px; padding: 40px; color: white;">
                    
                    <div style="text-align: center; margin-bottom: 30px;">
                        <h1 style="font-size: 32px; margin: 0; background: linear-gradient(135deg, #64c8ff 0%, #9370db 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;">Orion AI</h1>
                    </div>

                    <h2 style="font-size: 24px; color: #64c8ff; margin: 0 0 16px 0;">Password Reset Request</h2>
                    
                    <p style="font-size: 14px; color: rgba(255, 255, 255, 0.8); line-height: 1.6; margin: 0 0 20px 0;">
                        Hi {user_name},<br><br>
                        We received a request to reset the password for your Orion AI account. Click the button below to create a new password.
                    </p>

                    <div style="text-align: center; margin: 30px 0;">
                        <a href="{reset_link}" style="
                            display: inline-block;
                            background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
                            color: white;
                            padding: 14px 32px;
                            border-radius: 10px;
                            text-decoration: none;
                            font-weight: bold;
                            font-size: 14px;
                            border: none;
                            cursor: pointer;
                            box-shadow: 0 8px 24px rgba(255, 107, 107, 0.3);
                        ">Reset Password</a>
                    </div>

                    <p style="font-size: 12px; color: rgba(255, 255, 255, 0.6); line-height: 1.6; margin: 20px 0;">
                        Or copy and paste this link in your browser:<br>
                        <code style="background: rgba(0, 0, 0, 0.3); padding: 8px; border-radius: 6px; word-break: break-all; font-size: 11px; color: #ff8787;">{reset_link}</code>
                    </p>

                    <hr style="border: none; border-top: 1px solid rgba(100, 200, 255, 0.2); margin: 30px 0;">

                    <div style="background: rgba(255, 107, 107, 0.1); border-left: 3px solid rgba(255, 107, 107, 0.5); padding: 12px; border-radius: 6px; margin-bottom: 20px;">
                        <p style="font-size: 12px; color: rgba(255, 255, 255, 0.7); margin: 0;">
                            ⏰ <strong>This link expires in 1 hour.</strong> If you didn't request a password reset, please ignore this email and your account will remain secure.
                        </p>
                    </div>

                    <p style="font-size: 12px; color: rgba(255, 255, 255, 0.5); margin: 0;">
                        © 2024 Orion AI. All rights reserved.<br>
                        This is an automated message, please don't reply to this email.
                    </p>
                </div>
            </body>
        </html>
        """

        msg.attach(MIMEText(html, "html"))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SENDER_EMAIL, to_email, msg.as_string())

        print(f"✅ Password reset email sent to {to_email}")
        return True
    except Exception as e:
        print(f"❌ Email error: {e}")
        return False


# Yeh function apne existing email_service.py mein add karo


def send_otp_email(to_email: str, otp: str, user_name: str = "User") -> bool:
    """OTP email bhejo"""
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "Orion AI - Password Reset OTP 🔐"
        msg["From"] = f"{SENDER_NAME} <{SENDER_EMAIL}>"
        msg["To"] = to_email

        html = f"""
        <html style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;">
            <body style="background: linear-gradient(135deg, #0a0a0f 0%, #1a0a2e 100%); margin: 0; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background: rgba(255,255,255,0.05);
                     border: 1px solid rgba(100,200,255,0.2); border-radius: 16px; padding: 40px; color: white;">

                    <div style="text-align: center; margin-bottom: 30px;">
                        <h1 style="font-size: 28px; margin: 0;
                            background: linear-gradient(135deg, #64c8ff 0%, #9370db 100%);
                            -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
                            ✨ Orion AI
                        </h1>
                    </div>

                    <h2 style="color: #64c8ff; margin: 0 0 12px 0;">Password Reset OTP</h2>
                    <p style="color: rgba(255,255,255,0.8); font-size: 14px; line-height: 1.6; margin: 0 0 24px 0;">
                        Salam {user_name}!<br>
                        Tumhara one-time password (OTP) neeche hai:
                    </p>

                    <!-- Big OTP box -->
                    <div style="text-align: center; margin: 30px 0;">
                        <div style="display: inline-block; background: rgba(100,200,255,0.1);
                             border: 2px solid rgba(100,200,255,0.4); border-radius: 16px;
                             padding: 24px 48px;">
                            <span style="font-size: 42px; font-weight: bold; letter-spacing: 12px; color: #64c8ff;">
                                {otp}
                            </span>
                        </div>
                    </div>

                    <div style="background: rgba(255,107,107,0.1); border-left: 3px solid #ff6b6b;
                         padding: 12px 16px; border-radius: 6px; margin: 20px 0;">
                        <p style="color: rgba(255,255,255,0.8); font-size: 13px; margin: 0;">
                            ⏰ <strong>Yeh OTP 10 minute mein expire ho jayega.</strong><br>
                            Agar tumne request nahi ki, is email ko ignore karo.
                        </p>
                    </div>

                    <p style="font-size: 12px; color: rgba(255,255,255,0.5); margin: 20px 0 0 0;">
                        © 2024 Orion AI. Automated message hai, reply mat karo.
                    </p>
                </div>
            </body>
        </html>
        """

        msg.attach(MIMEText(html, "html"))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SENDER_EMAIL, to_email, msg.as_string())

        print(f"✅ OTP email sent to {to_email}")
        return True

    except Exception as e:
        print(f"❌ OTP email error: {e}")
        return False


def send_welcome_email(to_email: str, user_name: str = "User"):
    """Send welcome email after verification"""
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "Welcome to Orion AI! 🎉"
        msg["From"] = f"{SENDER_NAME} <{SENDER_EMAIL}>"
        msg["To"] = to_email

        html = f"""
        <html style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;">
            <body style="background: linear-gradient(135deg, #0a0a0f 0%, #1a0a2e 100%); margin: 0; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background: rgba(255, 255, 255, 0.05); backdrop-filter: blur(10px); border: 1px solid rgba(100, 200, 255, 0.2); border-radius: 16px; padding: 40px; color: white;">
                    
                    <div style="text-align: center; margin-bottom: 30px;">
                        <h1 style="font-size: 32px; margin: 0; background: linear-gradient(135deg, #64c8ff 0%, #9370db 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;">Orion AI</h1>
                    </div>

                    <h2 style="font-size: 28px; color: #64c8ff; margin: 0 0 16px 0;">Your Account is Ready! 🚀</h2>
                    
                    <p style="font-size: 14px; color: rgba(255, 255, 255, 0.8); line-height: 1.6; margin: 0 0 20px 0;">
                        Hey {user_name}!<br><br>
                        Your email has been verified and your account is now active. You can start using all features of Orion AI right away!
                    </p>

                    <div style="background: rgba(100, 200, 255, 0.1); border-radius: 10px; padding: 20px; margin: 30px 0; border-left: 4px solid #64c8ff;">
                        <h3 style="color: #64c8ff; margin-top: 0;">✨ What You Can Do Now:</h3>
                        <ul style="color: rgba(255, 255, 255, 0.8); font-size: 13px; line-height: 1.8; margin: 0; padding-left: 20px;">
                            <li>💬 Have intelligent conversations with Orion</li>
                            <li>📸 Analyze images and get instant insights</li>
                            <li>📄 Ask questions about your PDF documents</li>
                            <li>🎤 Use voice input for hands-free chatting</li>
                            <li>🌍 Translate text into multiple languages</li>
                        </ul>
                    </div>

                    <p style="font-size: 12px; color: rgba(255, 255, 255, 0.6); line-height: 1.6; margin: 20px 0;">
                        Need help? Check out our documentation or contact our support team anytime.
                    </p>

                    <p style="font-size: 12px; color: rgba(255, 255, 255, 0.5); margin: 0;">
                        © 2024 Orion AI. All rights reserved.
                    </p>
                </div>
            </body>
        </html>
        """

        msg.attach(MIMEText(html, "html"))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SENDER_EMAIL, to_email, msg.as_string())

        print(f"✅ Welcome email sent to {to_email}")
        return True
    except Exception as e:
        print(f"❌ Email error: {e}")
        return False
