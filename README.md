# DocHealth AI

**PDF laboratory-report extraction demo**, built using React, Vite, Tailwind CSS, FastAPI, PyMuPDF, Tesseract OCR, SQLAlchemy and SQLite/PostgreSQL.

**Website:** https://dochealthai.vercel.app/  
**Source:** https://github.com/Jadav-Ruthwik/DocHealth-AI

> **Important: demonstration only. Do not upload real medical records.** Accounts and server-side ownership checks are implemented, but this system has not been audited for sensitive patient data, medical compliance, or operational security. Not a diagnostic tool.

## Implemented features

- Upload PDF reports (up to 10 MB).
- Extract embedded text or process image-based PDF pages using Tesseract OCR.
- Extract supported assays with curated patterns and unfamiliar numeric/qualitative tests using a generic lab-table parser (name, value, unit and any stated reference limits).
- Show a neutral **No Reference** classification if the PDF supplies no trustworthy reference range; do not invent one.
- Review all recovered OCR/PDF text in report details so users can spot tests the parser missed.
- Compare recognized values against reference ranges from the uploaded document.
- View, list, delete and download a generated analysis PDF for saved reports.
- Estimated frontend processing indicator (not a real backend progress percentage).

## Known limitations

- The generic parser is **not guaranteed to recognize every laboratory test or report layout**. OCR errors, multi-line tables and unusual values can produce missed or incorrectly associated tests. Always compare extracted results and raw OCR text with the original report.
- Email/password sign-in and per-user report ownership are implemented in this branch; however, formal security review, email verification, privacy policy, retention controls, and encryption-at-rest guarantees are not implemented.
- The rule-based assistant, per-account analytics, report timeline, and basic settings are functional. No generative clinical assistant or notification service is implemented. Password recovery requires a configured transactional email sender.
- The application saves extracted text and results, but not the original PDF file. Existing pre-upgrade demo records are intentionally not migrated into account-owned storage.
- Configure a durable PostgreSQL `DATABASE_URL` for hosted environments. The default SQLite database can disappear on ephemeral filesystems.
- Long OCR jobs may hit request timeout or server resource limits.

## Run locally

### Backend (PowerShell)

Install Python 3.13 and Tesseract OCR (make sure `tesseract.exe` is available in PATH).

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

### Frontend (a second PowerShell terminal)

```powershell
cd frontend
npm ci
$env:VITE_API_URL="http://127.0.0.1:8000"
npm run dev
```

The hosted frontend uses `VITE_API_URL` pointing to the deployed FastAPI backend. Vite environment variables are publicly embedded in browser assets; never store secrets in them.

## Account setup

The new authenticated backend requires `DOCHEALTH_SECRET_KEY` as a long, random secret in the production service environment. This signs 12-hour bearer tokens. The frontend retains a token in per-tab session storage. Configure persistent `DATABASE_URL` (PostgreSQL) and `FRONTEND_ORIGINS` for the deployed frontend. **Never put secrets in `VITE_*` variables.**

### Email-based password recovery

The login screen includes a **Forgot password?** link. Recovery is secure and one-time-use, but email delivery is **disabled until you configure a sender**. It uses the Resend HTTPS API rather than SMTP.

1. Create a Resend account at https://resend.com and verify a sending domain in the Resend dashboard. Resend test senders may be limited to your own verified email.
2. In the **Render backend Environment** settings (not Vercel), set:
   - `RESEND_API_KEY` — private email API key from Resend.
   - `RESET_FROM_EMAIL` — a verified sender, for example `DocHealth AI <noreply@yourdomain.com>`.
   - `APP_PUBLIC_URL` — `https://dochealthai.vercel.app`.
3. Save and redeploy the Render backend. Never put the API key in GitHub, the frontend, or chat.
4. Test the complete flow with an account whose inbox you control: **Forgot password? → email link → new password → sign in**.

Recovery links expire in **20 minutes**, are stored as SHA-256 digests, and can be used only once. Requests use a generic response to avoid account enumeration. The backend responds with an explicit unavailable error if email is not configured; the frontend must not suggest that an email was delivered in that case.

The email registration flow does not yet verify ownership before an account is created, and the application is not approved for handling real patient information.


> Migration note: the authenticated version uses new `app_users` and `secure_medical_reports` tables. Legacy unauthenticated demo reports are not publicly exposed or automatically assigned to accounts. Back them up and manage their retention before a production rollout.

## API routes

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Backend health |
| POST | `/api/auth/register` | Create user and return access token |
| POST | `/api/auth/login` | Sign in |
| GET | `/api/auth/me` | Validate session |
| POST | `/api/auth/forgot-password` | Request email reset link |
| POST | `/api/auth/reset-password` | Set password with an expiring token |
| GET | `/api/stats` | Account-scoped summary |
| POST | `/api/reports/upload` | Analyze and save PDF |
| GET | `/api/reports` | List saved reports |
| GET | `/api/reports/{id}` | Retrieve extracted results |
| DELETE | `/api/reports/{id}` | Delete saved results |
| GET | `/api/reports/{id}/download` | Download analysis PDF |
| POST | `/api/reports/{id}/ask` | Rule-based Q&A on extracted values |

**Report endpoints require a valid bearer token and enforce server-side ownership. This is still not ready for real patient information.**

## Automated tests

```powershell
cd backend
python -m unittest discover -s tests -v
```

## Before accepting actual medical records

Add authenticated users, access controls on every read/write route, strong at-rest and transit protection, privacy and deletion policies, rate limiting, server-side input limits, and comprehensive extraction validation. Do not assume a medical report is complete merely because parsing returns one or more test results.

## License

No license file is included. All rights reserved by default unless a license is added.
