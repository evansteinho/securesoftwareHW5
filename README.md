# Carbon Credits Exchange

A secure web application for trading carbon credits, built with Flask. This project demonstrates comprehensive web security best practices including defenses against XSS, CSRF, SQL Injection, User Enumeration, and more.

Built for **LMU CMSI 4071 — Secure Software Development (HW5)**.

## Theme

Instead of a traditional banking app, users hold and transfer **carbon credits** — a fun, eco-themed twist with nature animations (floating leaves, pulsing icons, and animated progress bars).

## Quick Start

```bash
# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Seed the database with test users
python seed.py

# 4. Run the app
python app.py
```

Then visit [http://localhost:3002](http://localhost:3002).

### Test Accounts

| Email | Password |
|---|---|
| alice@example.com | password1 |
| bob@example.com | password2 |
| carol@example.com | password3 |

## Features

- **User Registration & Login** with secure password storage
- **Dashboard** showing carbon credit accounts with animated visualizations
- **Account Details** with ownership verification
- **Carbon Credit Transfers** between accounts with full validation
- **Responsive Design** with earth-tone CSS styling and nature animations

## Security Defenses

Every security measure is **extensively commented** in the source code. Here's a summary:

### 1. SQL Injection Prevention
All database queries use **parameterized statements** (`?` placeholders). User input is never interpolated into SQL strings. Even if an attacker enters `' OR 1=1 --` as their email, it's treated as a literal string value by the database driver.

**See:** `app.py` — every `db.execute()` call.

### 2. XSS (Cross-Site Scripting) Prevention
- **Jinja2 auto-escaping** is enabled by default. All template variables (`{{ variable }}`) are automatically HTML-escaped.
- We never use the `|safe` filter or `Markup()` to bypass escaping.
- We never compose HTML with f-strings or string concatenation.
- If a user registers with the name `<script>alert(1)</script>`, it renders as literal text.

**See:** All files in `templates/`.

### 3. CSRF (Cross-Site Request Forgery) Prevention
- **Flask-WTF CSRFProtect** generates and validates tokens on every state-changing request (POST).
- Every form includes `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}" />`.
- The **SameSite=Strict** cookie attribute provides a second layer of CSRF defense.

**See:** `app.py` (CSRFProtect initialization), all form templates.

### 4. Password Storage (PBKDF2)
- Passwords are **never stored in plaintext**.
- We use `werkzeug.security.generate_password_hash()` which applies **PBKDF2-SHA256** with a random salt.
- Each password gets a unique salt, preventing rainbow table attacks.
- Even if the database is compromised, passwords cannot be recovered without brute-forcing each hash individually.

**See:** `app.py` — `/register` and `/login` routes.

### 5. User Enumeration Defense
Three layers of protection:
1. **Generic error messages**: Both "user not found" and "wrong password" return the same message: *"Invalid credentials."*
2. **Timing attack prevention**: When a user is not found, we still run `check_password_hash` against a dummy hash to equalize response times.
3. **Registration defense**: Attempting to register an existing email shows a generic message rather than confirming the email exists.

**See:** `app.py` — `/login` and `/register` routes.

### 6. Authentication (JWT)
- Signed JWT tokens (HS256) with 60-minute expiration.
- Stored in **HttpOnly** cookies (JavaScript cannot access them).
- **SameSite=Strict** prevents the cookie from being sent with cross-origin requests.
- Invalid or expired tokens result in redirect to login.

**See:** `app.py` — `create_jwt()`, `get_logged_in_user()`, `/login` route.

### 7. Authorization (IDOR Prevention)
- Every protected route verifies the JWT and checks **resource ownership**.
- The `/details/<id>` route checks that `account.owner == logged_in_user`.
- The `/transfer` route checks that the source account belongs to the authenticated user.
- Users cannot access or transfer from accounts they don't own.

**See:** `app.py` — `/details`, `/transfer` routes.

### 8. Input Validation
- Email format validation with regex.
- Password minimum length enforcement (8 characters).
- Transfer amount must be a positive integer, capped at 1,000.
- Account IDs must be positive integers.
- Flask's `<int:account_id>` URL converter rejects non-numeric IDs.

**See:** `app.py` — `validate_email()`, `validate_positive_integer()`, all routes.

### 9. Database Integrity
- `CHECK(balance >= 0)` constraint prevents negative balances at the DB level.
- Foreign key enforcement links accounts to valid users.
- Atomic transactions ensure transfers are all-or-nothing.

**See:** `schema.sql`, `app.py` — `/transfer` route.

## Project Structure

```
securesoftwareHW5/
├── app.py              # Main Flask application (extensively commented)
├── schema.sql          # Database schema with integrity constraints
├── seed.py             # Test data seeder
├── requirements.txt    # Python dependencies
├── README.md           # This file
├── static/
│   └── style.css       # Earth-tone styling with leaf animations
└── templates/
    ├── layout.html     # Base template with nav and flash messages
    ├── login.html      # Login form with CSRF token
    ├── register.html   # Registration form with CSRF token
    ├── dashboard.html  # Account overview with animated cards
    ├── details.html    # Single account details with ownership check
    └── transfer.html   # Transfer form with validation rules
```

## Technologies

- **Flask** — Python micro web framework
- **Flask-WTF** — CSRF protection
- **PyJWT** — JSON Web Token authentication
- **SQLite** — Lightweight relational database
- **Werkzeug** — Password hashing (PBKDF2-SHA256)
- **Jinja2** — Templating engine with auto-escaping
