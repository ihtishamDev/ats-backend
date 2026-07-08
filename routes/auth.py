import os
import secrets
import smtplib
import asyncio
from datetime import datetime, timezone, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


from fastapi import APIRouter, Depends, HTTPException, status

from auth_utils import (
    create_access_token,
    get_current_user,
    hash_password,
    user_to_out,
    verify_password,
)
from database import users_col, otp_col
from models import (
    ForgotPasswordRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserLogin,
    UserOut,
    UserRegister,
    VerifyOTPRequest,
)

router = APIRouter()

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER)


def _send_email_sync(to_email: str, otp: str):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "ATS — Password Reset OTP"
    msg["From"]    = f"Airways Transit Services <{SMTP_FROM}>"
    msg["To"]      = to_email

    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:480px;margin:0 auto">
      <div style="background:linear-gradient(135deg,#0d1b3e,#1e3a8a);padding:32px 24px;border-radius:16px 16px 0 0;text-align:center">
        <h1 style="color:#fff;margin:0;font-size:22px;font-weight:900;letter-spacing:-0.5px">Airways Transit Services</h1>
        <p style="color:#93c5fd;margin:6px 0 0;font-size:13px">Challan Management System</p>
      </div>
      <div style="background:#fff;padding:32px 24px;border:2px solid #e2e8f0;border-top:none;border-radius:0 0 16px 16px">
        <h2 style="margin:0 0 8px;color:#1e293b;font-size:18px">Password Reset Request</h2>
        <p style="color:#64748b;font-size:14px;margin:0 0 24px">Use the OTP below to reset your password. It expires in <strong>10 minutes</strong>.</p>
        <div style="background:#f1f5f9;border:2px dashed #cbd5e1;border-radius:12px;padding:20px;text-align:center;margin-bottom:24px">
          <p style="margin:0 0 4px;font-size:12px;color:#94a3b8;font-weight:700;letter-spacing:2px;text-transform:uppercase">Your OTP</p>
          <p style="margin:0;font-size:40px;font-weight:900;letter-spacing:10px;color:#0d1b3e">{otp}</p>
        </div>
        <p style="color:#94a3b8;font-size:12px;margin:0">If you did not request this, you can safely ignore this email.</p>
      </div>
    </div>
    """
    msg.attach(MIMEText(html, "html"))

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.ehlo()
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.sendmail(SMTP_FROM, to_email, msg.as_string())


async def send_otp_email(to_email: str, otp: str):
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, _send_email_sync, to_email, otp)


# ── Auth Routes ──────────────────────────────────────────────────────────────

@router.post("/register", response_model=TokenResponse)
async def register(payload: UserRegister):
    if await users_col.count_documents({}) > 0:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Registration closed. Contact your administrator.",
        )

    user_doc = {
        "username":   payload.username,
        "password":   hash_password(payload.password),
        "full_name":  payload.full_name,
        "email":      payload.email.strip().lower(),
        "role":       "admin",
        "created_at": datetime.now(timezone.utc),
    }
    result = await users_col.insert_one(user_doc)
    user_doc["_id"] = result.inserted_id

    token = create_access_token({"sub": str(user_doc["_id"])})
    return TokenResponse(access_token=token, user=user_to_out(user_doc))


@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLogin):
    user = await users_col.find_one({"username": payload.username})
    if not user or not verify_password(payload.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    token = create_access_token({"sub": str(user["_id"])})
    return TokenResponse(access_token=token, user=user_to_out(user))


@router.get("/me", response_model=UserOut)
async def me(current_user: UserOut = Depends(get_current_user)):
    return current_user


@router.post("/logout")
async def logout():
    return {"message": "Logged out successfully"}


@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest):
    email = payload.email.strip().lower()
    user  = await users_col.find_one({"email": email})
    if not user:
        # Generic message — don't reveal whether email exists
        return {"message": "If that email is registered, an OTP has been sent."}

    otp = str(secrets.randbelow(900000) + 100000)   # 6-digit OTP

    # Delete any existing OTP for this email then store the new one
    await otp_col.delete_many({"email": email})
    await otp_col.insert_one({
        "email":      email,
        "otp":        otp,
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10),
    })

    try:
        await send_otp_email(email, otp)
    except Exception as exc:
        await otp_col.delete_many({"email": email})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send email: {exc}",
        )

    return {"message": "If that email is registered, an OTP has been sent."}


# @router.post("/reset-password")
# async def reset_password(payload: ResetPasswordRequest):
#     email = payload.email.strip().lower()

#     if len(payload.new_password) < 6:
#         raise HTTPException(
#             status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
#             detail="New password must be at least 6 characters.",
#         )

#     record = await otp_col.find_one({"email": email})
#     if not record or record["otp"] != payload.otp:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail="Invalid or expired OTP.",
#         )

#     if datetime.now(timezone.utc) > record["expires_at"]:
#         await otp_col.delete_many({"email": email})
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail="OTP has expired. Please request a new one."
#         )

#     await users_col.update_one(
#         {"email": email},
#         {"$set": {"password": hash_password(payload.new_password)}}
#     )
#     await otp_col.delete_many({"email": email})

#     return {"message": "Password reset successfully. You can now log in."}
@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest):

    email = payload.email.strip().lower()

    if len(payload.new_password) < 6:
        raise HTTPException(
            status_code=422,
            detail="Password must be at least 6 characters."
        )

    user = await users_col.find_one({"email": email})

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found."
        )

    await users_col.update_one(
        {"email": email},
        {
            "$set": {
                "password": hash_password(payload.new_password)
            }
        }
    )

    await otp_col.delete_many({"email": email})

    return {
        "message":"Password reset successfully."
    }

@router.post("/verify-otp")
async def verify_otp(payload: VerifyOTPRequest):

    email = payload.email.strip().lower()

    record = await otp_col.find_one({"email": email})

    if not record:
        raise HTTPException(
            status_code=400,
            detail="OTP not found."
        )

    if record["otp"] != payload.otp:
        raise HTTPException(
            status_code=400,
            detail="Invalid OTP."
        )

    expires_at = record["expires_at"]

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if datetime.now(timezone.utc) > expires_at:
        await otp_col.delete_many({"email": email})
        raise HTTPException(
            status_code=400,
            detail="OTP has expired."
        )

    return {
        "message": "OTP verified successfully."
    }