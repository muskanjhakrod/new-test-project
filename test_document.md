# Vinayak Collection — Authentication & Testing Documentation (`test_document.md`)

## 1. Overview & Tech Stack
This document details the pure-Python authentication system implemented for the **Vinayak Collection** storefront, supporting **Google OAuth**, **Email & Password (with email verification)**, and **Phone Number + OTP**, along with local setup and testing details.

* **Backend Framework:** Python 3, Flask (`app.py`)
* **Google OAuth 2.0:** `Authlib` (server-side OpenID Connect flow)
* **Password Security & Verification Tokens:** `Werkzeug` (`generate_password_hash`, `check_password_hash`) & `itsdangerous` (`URLSafeTimedSerializer`)
* **Email Delivery:** Python `smtplib` over SSL (`smtp.gmail.com:465`)
* **Database:** MongoDB Atlas (`PyMongo`) — `vinayak_collection` database (`users` and `otps` collections)
* **Frontend:** Vanilla HTML5, CSS3, JavaScript (`templates/auth.html`, `templates/index.html`, `static/auth.css`)

---

## 2. Project Structure

```text
vinayak-website/
├── app.py                  # Flask routes for Google OAuth, Email Auth, Phone OTP & Logout
├── requirements.txt        # Python dependencies
├── .env                    # Secret credentials (excluded from GitHub via .gitignore)
├── .gitignore              # Ignores .env and .venv/
├── test_document.md        # Documentation & testing guide
├── templates/
│   ├── index.html          # Storefront homepage with Sign In / Sign Out header state
│   └── auth.html           # Multi-provider authentication page
└── static/
    ├── style.css           # Storefront CSS
    ├── auth.css            # Authentication page CSS
    ├── script.js           # Storefront JS
    └── assets/             # Product and editorial images
```

---

## 3. How to Run Locally

> **Note:** Sensitive credentials (`.env`) are intentionally excluded from this GitHub repository for security. Create a `.env` file in the root folder using the template below before running the server.

### Step 1: Clone & Install Dependencies
```bash
git clone [https://github.com/muskanjhakrod/test-project.git](https://github.com/muskanjhakrod/test-project.git)
cd test-project
python -m venv .venv

# Activate virtual environment (Windows):
.venv\Scripts\activate
# Activate virtual environment (macOS/Linux):
source .venv/bin/activate

pip install -r requirements.txt
```

### Step 2: Create `.env` File
Create a `.env` file in the root folder (`vinayak-website/.env`):
```env
FLASK_SECRET_KEY=your_random_secret_key
MONGO_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority

# Google Cloud Console -> APIs & Services -> Credentials -> OAuth 2.0 Client ID
GOOGLE_CLIENT_ID=your_google_client_id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_google_client_secret

# Gmail SMTP (Optional — leave blank to print verification links in terminal)
SMTP_EMAIL=your_gmail@gmail.com
SMTP_APP_PASSWORD=your_16_char_gmail_app_password

# SMS Gateway (Optional — leave blank to print 6-digit OTPs in terminal)
FAST2SMS_API_KEY=
```

### Step 3: Start the Flask Server
```bash
python app.py
```
Open **`http://127.0.0.1:5000/auth`** in your browser to test Sign In and Sign Up.

---

## 4. Where OTPs Are Sent & Why Live Mobile SMS Is Not Dispatched

### Where to Find the OTP During Testing
When a user enters a 10-digit mobile number on the **Phone OTP** tab and clicks **Send OTP**:
1. **Flask Terminal Console:** When `FAST2SMS_API_KEY` is left blank in `.env`, `app.py` generates a random 6-digit OTP and prints it directly in the terminal where `python app.py` is running:
   ```text
   [DEV SMS OTP] Phone: +919876543210 | OTP Code: 482910
   ```
2. **MongoDB Atlas (`otps` collection):** The generated 6-digit OTP and its 5-minute expiration timestamp (`expires_at`) are simultaneously saved in MongoDB under `vinayak_collection.otps`.

### Why Real SMS Messages Are Not Delivered to Mobile Phones
* **Indian Telecom DLT & Gateway Billing Requirements:** Dispatching automated transactional/OTP SMS messages to Indian mobile numbers (`+91`) requires a paid SMS gateway account (such as Fast2SMS, MSG91, or Twilio) **and mandatory TRAI DLT (Distributed Ledger Technology) business entity and sender ID registration**.
* **Development Fallback Mode:** To keep the project 100% free and runnable without paid third-party SMS credits or business DLT registration, `app.py` automatically falls back to printing the 6-digit OTP in the server terminal while preserving the full backend OTP generation, 5-minute expiration check, and MongoDB verification workflow. Once a valid DLT-approved API key is added to `FAST2SMS_API_KEY` in `.env`, live carrier SMS delivery works without any code changes.

---

## 5. Summary of Tested Flows

| Authentication Method | Route(s) | Verification Mechanism | Status |
| :--- | :--- | :--- | :--- |
| **Google OAuth 2.0** | `/login/google`, `/login/google/callback` | Google OpenID Connect (`Authlib`) | Working |
| **Email & Password** | `/signup/email`, `/verify/<token>`, `/login/email` | Signed 1-hour email verification link (`itsdangerous` + Gmail SMTP) | Working |
| **Phone Number + OTP** | `/send-otp`, `/verify-otp` | 6-digit server-generated OTP with 5-minute expiry (Dev terminal output + MongoDB) | Working (Dev Mode) |
| **Session Logout** | `/logout` | Clears Flask server session (`session.clear()`) | Working |
