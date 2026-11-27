Vinayak Collection — Authentication System Testing & Setup GuideThis document outlines the architecture, local setup instructions, testing procedures, and SMS OTP behavior for the Vinayak Collection authentication system built with 100% pure Python (Flask) and MongoDB Atlas.1. Tech Stack & Libraries UsedBackend Framework: Python 3.10+ & Flask (app.py) — handles routing, server-side sessions, password hashing, and form submissions.Google OAuth 2.0: Authlib — manages server-side Google login redirects (/login/google) and OAuth callbacks (/login/google/callback).Email & Password Security: Werkzeug Security (generate_password_hash, check_password_hash), itsdangerous (URLSafeTimedSerializer for time-limited verification links), and Python's built-in smtplib (Gmail SMTP over SSL).Database: MongoDB Atlas via PyMongo (vinayak_collection database with users and otps collections using partial filter unique indexes).Frontend: Vanilla HTML5, CSS3, and lightweight JavaScript for tab toggling (templates/auth.html, static/auth.css).2. Where the OTP Is Sent & Why Live Carrier SMS Is Not ArrivingWhere to Find the OTPIn Development Mode (Default): When FAST2SMS_API_KEY is left blank in .env, the backend generates a random 6-digit OTP, stores it in MongoDB (vinayak_collection.otps) with a 5-minute expiration, and prints it directly in the VS Code / Command Prompt terminal where python app.py is running:[DEV SMS OTP] Phone: +919876543210 | OTP Code: 482910
Backup Lookup: The active 6-digit otp code can also be inspected directly inside MongoDB Atlas → vinayak_collection → otps collection.Why a Real SMS Message Does Not Arrive on the PhoneIndian Telecom (TRAI) DLT Regulations: In India, commercial SMS gateways (such as Fast2SMS, MSG91, or Twilio) require a registered business DLT (Distributed Ledger Technology) Entity ID, Sender ID, and approved SMS template before telecom operators allow live OTP SMS delivery to mobile handsets.No Paid SMS Gateway Key Configured: To keep this project 100% free to run and test without paid SMS credits or DLT business registration, FAST2SMS_API_KEY is intentionally left blank, triggering the local terminal OTP fallback.How to Enable Live SMS in Production: Add a valid DLT-approved FAST2SMS_API_KEY in .env; send_sms_otp() in app.py will automatically switch from terminal logging to dispatching live carrier SMS messages without requiring code changes.3. How to Run LocallyNote: Sensitive credentials (.env and .venv/) are excluded from GitHub via .gitignore for security. Follow the steps below to configure your own environment variables and run the app.Step 1: Clone the Repository & Install Dependenciesgit clone https://github.com/muskanjhakrod/test-project.git
cd test-project

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
Step 2: Create the .env FileCreate a .env file in the root directory (vinayak-website/.env) and add your credentials:FLASK_SECRET_KEY=replace-with-a-random-secret-key
MONGO_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority

# Google Cloud Console -> APIs & Services -> Credentials -> OAuth 2.0 Client ID
GOOGLE_CLIENT_ID=your_google_client_id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_google_client_secret

# Gmail SMTP (Optional — if blank, email verification links print in the terminal)
SMTP_EMAIL=your_gmail@gmail.com
SMTP_APP_PASSWORD=your_16_char_gmail_app_password

# SMS Gateway (Leave blank to print 6-digit OTPs in the terminal for free testing)
FAST2SMS_API_KEY=
Step 3: Start the Flask Serverpython app.py
Open http://127.0.0.1:5000 in your browser and click Sign In (or navigate directly to http://127.0.0.1:5000/auth).4. Test Cases & Verification ChecklistAuth MethodTest StepsExpected ResultGoogle OAuthClick Continue with Google → Select Google accountRedirects to /, displays Hi, <First Name> in header, and upserts user in MongoDB users collection.Email Sign-UpSwitch to Create an account → Submit Name, Email & PasswordSends verification email (or prints /verify/<token> link in terminal). Blocks sign-in until verified.Email Sign-InClick verification link → Submit registered Email & PasswordVerifies hashed password, creates Flask session cookie, and redirects to homepage.Phone OTPClick Phone OTP tab → Enter 10-digit mobile number → Click Send OTPPrints [DEV SMS OTP] in terminal; entering the 6-digit code within 5 minutes logs user in.Sign OutClick Sign out in the top headerClears server session (session.clear()) and redirects back to /auth.
