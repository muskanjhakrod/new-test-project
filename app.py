import os
import random
import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta, timezone

import requests
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from authlib.integrations.flask_client import OAuth
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-secret-key")
serializer = URLSafeTimedSerializer(app.secret_key)

# --- MongoDB Atlas Setup ---
mongo_uri = os.getenv("MONGO_URI")
client = MongoClient(mongo_uri)
db = client["vinayak_collection"]
users_col = db["users"]
otp_col = db["otps"]

for old_idx in ("email_1", "phone_1"):
    if old_idx in users_col.index_information():
        users_col.drop_index(old_idx)

users_col.create_index(
    "email",
    unique=True,
    partialFilterExpression={"email": {"$type": "string"}},
)
users_col.create_index(
    "phone",
    unique=True,
    partialFilterExpression={"phone": {"$type": "string"}},
)

# --- Pure Python Google OAuth (Authlib) ---
oauth = OAuth(app)
google = oauth.register(
    name="google",
    client_id=os.getenv("GOOGLE_CLIENT_ID"),
    client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile"},
)

# --- Helper: Send Verification Email via Gmail SMTP ---
def send_verification_email(to_email, token):
    verify_url = url_for("verify_email", token=token, _external=True)
    smtp_user = os.getenv("SMTP_EMAIL")
    smtp_pass = os.getenv("SMTP_APP_PASSWORD")

    if not smtp_user or not smtp_pass:
        # Fallback for local testing if SMTP is not configured yet
        print(f"\n[DEV EMAIL LINK] Verify {to_email}: {verify_url}\n")
        return

    msg = EmailMessage()
    msg["Subject"] = "Verify your Vinayak Collection account"
    msg["From"] = smtp_user
    msg["To"] = to_email
    msg.set_content(f"Welcome to Vinayak Collection!\n\nClick this link to verify your email:\n{verify_url}\n\nThis link expires in 1 hour.")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(smtp_user, smtp_pass)
        smtp.send_message(msg)

# --- Helper: Send SMS OTP via Fast2SMS / SMS Gateway ---
def send_sms_otp(phone, otp_code):
    sms_api_key = os.getenv("FAST2SMS_API_KEY")
    if not sms_api_key:
        # Fallback for local testing when no SMS API key is added yet
        print(f"\n[DEV SMS OTP] Phone: {phone} | OTP Code: {otp_code}\n")
        return True

    # Example using Fast2SMS (India +91)
    clean_number = phone.replace("+91", "").strip()
    resp = requests.post(
        "https://www.fast2sms.com/dev/bulkV2",
        headers={"authorization": sms_api_key},
        json={"route": "otp", "variables_values": otp_code, "numbers": clean_number},
        timeout=10,
    )
    return resp.status_code == 200

# ================= ROUTES =================

@app.route("/")
def home():
    user = session.get("user")
    return render_template("index.html", user=user)

@app.route("/auth")
def auth_page():
    if "user" in session:
        return redirect(url_for("home"))
    otp_phone = session.get("pending_otp_phone")
    return render_template("auth.html", otp_phone=otp_phone)

# 1. GOOGLE OAUTH ROUTES
@app.route("/login/google")
def login_google():
    redirect_uri = url_for("google_callback", _external=True)
    return google.authorize_redirect(redirect_uri)

@app.route("/login/google/callback")
def google_callback():
    token = google.authorize_access_token()
    user_info = token.get("userinfo")
    if not user_info:
        flash("Google sign-in failed. Please try again.", "error")
        return redirect(url_for("auth_page"))

    email = user_info["email"].lower()
    name = user_info.get("name", email.split("@")[0])

    users_col.update_one(
        {"email": email},
        {
            "$set": {
                "name": name,
                "email": email,
                "email_verified": True,
                "provider": "google",
                "last_login": datetime.now(timezone.utc),
            },
            "$setOnInsert": {
                "wishlist": [],
                "cart": [],
                "created_at": datetime.now(timezone.utc),
            },
        },
        upsert=True,
    )

    session["user"] = {"name": name, "email": email, "provider": "google"}
    return redirect(url_for("home"))

# 2. EMAIL & PASSWORD ROUTES
@app.route("/signup/email", methods=["POST"])
def signup_email():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not name or not email or len(password) < 6:
        flash("Enter your name, valid email, and a password of at least 6 characters.", "error")
        return redirect(url_for("auth_page"))

    existing = users_col.find_one({"email": email})
    if existing:
        flash("An account with this email already exists. Please sign in.", "error")
        return redirect(url_for("auth_page"))

    users_col.insert_one({
        "name": name,
        "email": email,
        "password_hash": generate_password_hash(password),
        "email_verified": False,
        "provider": "email",
        "wishlist": [],
        "cart": [],
        "created_at": datetime.now(timezone.utc),
    })

    token = serializer.dumps(email, salt="email-verify")
    send_verification_email(email, token)
    flash(f"Verification link sent to {email}. Verify your email before signing in.", "ok")
    return redirect(url_for("auth_page"))

@app.route("/verify/<token>")
def verify_email(token):
    try:
        email = serializer.loads(token, salt="email-verify", max_age=3600)
        users_col.update_one({"email": email}, {"$set": {"email_verified": True}})
        flash("Email verified! You can now sign in.", "ok")
    except (SignatureExpired, BadSignature):
        flash("Verification link is invalid or expired. Please sign up again.", "error")
    return redirect(url_for("auth_page"))

@app.route("/login/email", methods=["POST"])
def login_email():
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    user = users_col.find_one({"email": email})
    if not user or not user.get("password_hash") or not check_password_hash(user["password_hash"], password):
        flash("Invalid email or password.", "error")
        return redirect(url_for("auth_page"))

    if not user.get("email_verified"):
        flash("Please click the verification link sent to your email before signing in.", "error")
        return redirect(url_for("auth_page"))

    users_col.update_one({"_id": user["_id"]}, {"$set": {"last_login": datetime.now(timezone.utc)}})
    session["user"] = {"name": user["name"], "email": email, "provider": "email"}
    return redirect(url_for("home"))

# 3. PHONE NUMBER + OTP ROUTES
@app.route("/send-otp", methods=["POST"])
def send_otp():
    country_code = request.form.get("country_code", "+91").strip()
    phone_num = request.form.get("phone", "").strip().replace(" ", "")
    if not phone_num.isdigit() or len(phone_num) < 10:
        flash("Enter a valid 10-digit mobile number.", "error")
        return redirect(url_for("auth_page"))

    full_phone = f"{country_code}{phone_num}"
    otp_code = f"{random.randint(100000, 999999)}"
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)

    otp_col.update_one(
        {"phone": full_phone},
        {"$set": {"otp": otp_code, "expires_at": expires_at}},
        upsert=True,
    )

    send_sms_otp(full_phone, otp_code)
    session["pending_otp_phone"] = full_phone
    flash(f"6-digit OTP sent to {full_phone}.", "ok")
    return redirect(url_for("auth_page"))

@app.route("/verify-otp", methods=["POST"])
def verify_otp():
    full_phone = session.get("pending_otp_phone")
    entered_otp = request.form.get("otp", "").strip()

    if not full_phone:
        flash("Session expired. Request a new OTP.", "error")
        return redirect(url_for("auth_page"))

    record = otp_col.find_one({"phone": full_phone})
    if not record or record["otp"] != entered_otp:
        flash("Incorrect OTP. Please try again.", "error")
        return redirect(url_for("auth_page"))

    if record["expires_at"].replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        flash("OTP expired. Please request a new one.", "error")
        return redirect(url_for("auth_page"))

    otp_col.delete_one({"phone": full_phone})
    session.pop("pending_otp_phone", None)

    users_col.update_one(
        {"phone": full_phone},
        {
            "$set": {
                "phone": full_phone,
                "provider": "phone",
                "last_login": datetime.now(timezone.utc),
            },
            "$setOnInsert": {
                "name": full_phone,
                "wishlist": [],
                "cart": [],
                "created_at": datetime.now(timezone.utc),
            },
        },
        upsert=True,
    )

    user_doc = users_col.find_one({"phone": full_phone})
    session["user"] = {"name": user_doc["name"], "phone": full_phone, "provider": "phone"}
    return redirect(url_for("home"))

@app.route("/reset-otp")
def reset_otp():
    session.pop("pending_otp_phone", None)
    return redirect(url_for("auth_page"))

# 4. LOGOUT ROUTE
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth_page"))

if __name__ == "__main__":
    app.run(debug=True)