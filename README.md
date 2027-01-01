# DocHealth AI

**PDF laboratory-report extraction demo**, built using React, Vite, Tailwind CSS, FastAPI, PyMuPDF, Tesseract OCR, SQLAlchemy and SQLite/PostgreSQL.

**Website:** https://dochealthai.vercel.app/  
**Source:** https://github.com/Jadav-Ruthwik/DocHealth-AI

> **Important: demonstration only. Do not upload real medical records.** The current backend does not authenticate users or enforce report-level ownership. Reports can be viewed and deleted through unauthenticated API endpoints. This is not a clinical diagnostic tool.

## Implemented features

- Upload PDF reports (up to 10 MB).
- Extract embedded text or process image-based PDF pages using Tesseract OCR.
- Identify a limited set of lab test values, units and ranges with regular expressions.
- Compare recognized values against reference ranges from the uploaded document.
- View, list, delete and download a generated analysis PDF for saved reports.
- Estimated frontend processing indicator (not a real backend progress percentage).

## Known limitations

- Regex-based extraction is format-specific. OCR or parser errors can skip tests or produce incorrect values. Verify every extraction against the original report.
- No sign-in, patient-specific access control, privacy policy, retention controls, or encryption-at-rest guarantee is implemented.
- Assistant, analytics, history, settings, and notifications are placeholders.
- The application saves extracted text and results, but not the original PDF file.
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

## API routes

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Backend health |
| POST | `/api/reports/upload` | Analyze and save PDF |
| GET | `/api/reports` | List saved reports |
| GET | `/api/reports/{id}` | Retrieve extracted results |
| DELETE | `/api/reports/{id}` | Delete saved results |
| GET | `/api/reports/{id}/download` | Download analysis PDF |

**All report endpoints currently lack authentication. They are not safe for personal health information.**

## Automated tests

```powershell
cd backend
python -m unittest discover -s tests -v
```

## Before accepting actual medical records

Add authenticated users, access controls on every read/write route, strong at-rest and transit protection, privacy and deletion policies, rate limiting, server-side input limits, and comprehensive extraction validation. Do not assume a medical report is complete merely because parsing returns one or more test results.

## License

No license file is included. All rights reserved by default unless a license is added.
