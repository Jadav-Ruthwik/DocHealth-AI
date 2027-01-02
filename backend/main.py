"""Authenticated DocHealth AI lab-report analysis demo. Not for clinical use."""
import os
import time

import pymupdf
from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.assistant import answer_report_question
from app.auth import current_user, hash_password, issue_token, limit_auth_attempts, verify_password
from app.database import Base, engine, get_db
from app.models import AppUser, MedicalReport
from app.schemas import Credentials, ReportQuestion, PasswordResetRequest, PasswordResetConfirm, ProfileNameUpdate
from app.profile import profile_dict, update_name, update_avatar, remove_avatar
from app.password_reset import request_reset, consume_reset
from app.services.medical_extractor import extract_medical_results
from app.services.medical_validator import validate_medical_document
from app.services.ocr_service import extract_text_with_ocr
from app.services.pdf_generator import generate_medical_report_pdf

Base.metadata.create_all(bind=engine)
app = FastAPI(title="DocHealth AI", version="2.0.0", description="Authenticated medical PDF extraction demo. Not medical advice.")
origins = [origin.strip() for origin in os.getenv(
    "FRONTEND_ORIGINS", "http://localhost:5173,https://dochealthai.vercel.app"
).split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False,
                   allow_methods=["GET", "POST", "DELETE"],
                   allow_headers=["Authorization", "Content-Type"])


@app.get("/")
def home():
    return {"project": "DocHealth AI", "version": "2.0.0", "message": "Demo API running. Authentication required."}


@app.get("/api/health")
def health():
    return {"status": "healthy", "version": "2.0.0"}


@app.post("/api/auth/register", status_code=201)
def register(payload: Credentials, request: Request, db: Session = Depends(get_db)):
    limit_auth_attempts(request)
    if db.query(AppUser).filter(AppUser.email == payload.email).first():
        raise HTTPException(409, "An account with this email already exists.")
    user = AppUser(email=payload.email, password_hash=hash_password(payload.password))
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists.")
    return {"access_token": issue_token(user.id), "token_type": "bearer",
            "user": profile_dict(user)}


@app.post("/api/auth/login")
def login(payload: Credentials, request: Request, db: Session = Depends(get_db)):
    limit_auth_attempts(request)
    user = db.query(AppUser).filter(AppUser.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password.")
    return {"access_token": issue_token(user.id), "token_type": "bearer",
            "user": {"id": user.id, "email": user.email}}


@app.post("/api/auth/forgot-password")
def forgot_password(payload: PasswordResetRequest, request: Request, db: Session = Depends(get_db)):
    limit_auth_attempts(request)
    return request_reset(db, payload.email)


@app.post("/api/auth/reset-password")
def reset_password(payload: PasswordResetConfirm, request: Request, db: Session = Depends(get_db)):
    limit_auth_attempts(request)
    return consume_reset(db, payload.token, payload.new_password)


@app.get("/api/auth/me")
def me(user: AppUser = Depends(current_user)):
    return profile_dict(user)


@app.get("/api/profile")
def get_profile(user: AppUser = Depends(current_user)):
    return profile_dict(user)


@app.post("/api/profile/name")
def change_profile_name(payload: ProfileNameUpdate, user: AppUser = Depends(current_user),
                        db: Session = Depends(get_db)):
    return update_name(db, user, payload.display_name)


@app.post("/api/profile/avatar")
async def upload_profile_avatar(file: UploadFile = File(...), user: AppUser = Depends(current_user),
                                db: Session = Depends(get_db)):
    if file.content_type not in ("image/jpeg", "image/png", "image/webp"):
        raise HTTPException(400, "Use a JPG, PNG or WebP image.")
    content = await file.read(2 * 1024 * 1024 + 1)
    await file.close()
    return update_avatar(db, user, content)


@app.delete("/api/profile/avatar")
def delete_profile_avatar(user: AppUser = Depends(current_user), db: Session = Depends(get_db)):
    return remove_avatar(db, user)


def owned(db: Session, user: AppUser, report_id: int) -> MedicalReport:
    result = db.query(MedicalReport).filter(
        MedicalReport.id == report_id, MedicalReport.owner_id == user.id
    ).first()
    if result is None:
        raise HTTPException(404, "Report not found.")
    return result


def serialize(report: MedicalReport, include_text=False):
    data = {"id": report.id, "filename": report.filename,
            "total_pages": report.total_pages,
            "total_tests_extracted": report.total_tests_extracted,
            "medical_results": report.medical_results,
            "ocr_used": bool(report.ocr_used),
            "created_at": report.created_at.isoformat()}
    if include_text:
        data["extracted_text"] = report.extracted_text
    return data


@app.post("/api/reports/upload")
async def upload_report(
    file: UploadFile = File(...),
    user: AppUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a PDF file.")
    content = await file.read(10 * 1024 * 1024 + 1)
    await file.close()
    if not content:
        raise HTTPException(400, "Uploaded file is empty.")
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(413, "File exceeds 10 MB.")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(400, "Not a valid PDF file.")

    try:
        with pymupdf.open(stream=content, filetype="pdf") as doc:
            if doc.needs_pass:
                raise HTTPException(400, "Password-protected PDFs are not supported.")
            count = len(doc)
            if not 1 <= count <= 20:
                raise HTTPException(413, "PDF must contain 1–20 pages.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "Unable to read this PDF.")

    started = time.monotonic()
    try:
        # Worker thread keeps synchronous OCR off the async event loop.
        extracted, ocr_used = await run_in_threadpool(extract_text_with_ocr, content)
    except Exception:
        raise HTTPException(422, "Unable to extract text from this PDF.")

    tests = extract_medical_results(extracted)

    # Some medical PDFs put each table cell on a separate PyMuPDF text
    # line. A second, flattened pass recovers the label/value/unit/range
    # sequence in those files without logging or exposing patient text.
    # Merge by test name, preserving the coordinate-aware result first.
    try:
        with pymupdf.open(stream=content, filetype="pdf") as source_pdf:
            fallback_text = "\n".join(
                " ".join(page.get_text("text").split())
                for page in source_pdf
            )
        fallback_tests = extract_medical_results(fallback_text)
        seen = {item["test_name"] for item in tests}
        for item in fallback_tests:
            if item["test_name"] not in seen:
                tests.append(item)
                seen.add(item["test_name"])
    except Exception as error:
        # Nonfatal: primary OCR extraction can still succeed independently.
        print(f"Secondary PDF text pass unavailable: {type(error).__name__}")

    print(f"Recognized {len(tests)} supported laboratory markers (no medical content logged)")
    validation = validate_medical_document(extracted, tests)
    if not validation["valid"]:
        raise HTTPException(422, validation["message"])

    report = MedicalReport(
        owner_id=user.id,
        filename=os.path.basename(file.filename.replace("\\", "/"))[:255],
        total_pages=count,
        total_tests_extracted=len(tests),
        medical_results=tests,
        extracted_text=extracted,
        ocr_used=int(ocr_used),
    )
    try:
        db.add(report)
        db.commit()
        db.refresh(report)
    except Exception:
        db.rollback()
        raise HTTPException(500, "Unable to save this report.")

    print(f"Report {report.id}: {len(tests)} supported tests, OCR={bool(ocr_used)}, {time.monotonic() - started:.1f}s")
    return {**serialize(report), "validation": validation,
            "message": "Report processed and saved successfully."}


@app.get("/api/reports")
def get_reports(user: AppUser = Depends(current_user), db: Session = Depends(get_db)):
    reports = db.query(MedicalReport).filter(MedicalReport.owner_id == user.id).order_by(
        MedicalReport.created_at.desc()
    ).all()
    return [{key: value for key, value in serialize(r).items() if key != "medical_results"} for r in reports]


@app.get("/api/reports/{report_id}")
def get_report(report_id: int, user: AppUser = Depends(current_user),
               db: Session = Depends(get_db)):
    return serialize(owned(db, user, report_id), include_text=True)


@app.delete("/api/reports/{report_id}")
def delete_report(report_id: int, user: AppUser = Depends(current_user),
                  db: Session = Depends(get_db)):
    report = owned(db, user, report_id)
    try:
        db.delete(report)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(500, "Unable to delete this report.")
    return {"success": True, "report_id": report_id}


@app.get("/api/reports/{report_id}/download")
def download_report_pdf(report_id: int, user: AppUser = Depends(current_user),
                        db: Session = Depends(get_db)):
    report = owned(db, user, report_id)
    try:
        buffer = generate_medical_report_pdf(report)
        return StreamingResponse(
            buffer, media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="DocHealthAI_Report_{report_id}.pdf"'}
        )
    except Exception:
        raise HTTPException(500, "Unable to generate the analysis PDF.")


@app.post("/api/reports/{report_id}/ask")
def ask_about_report(report_id: int, payload: ReportQuestion,
                     user: AppUser = Depends(current_user), db: Session = Depends(get_db)):
    return answer_report_question(owned(db, user, report_id), payload.question)


@app.get("/api/stats")
def stats(user: AppUser = Depends(current_user), db: Session = Depends(get_db)):
    reports = db.query(MedicalReport).filter(MedicalReport.owner_id == user.id).all()
    return {
        "total_reports": len(reports),
        "total_extracted_tests": sum(len(r.medical_results or []) for r in reports),
        "outside_reference_count": sum(
            item.get("status") in ("Above reference range", "Below reference range")
            for r in reports for item in (r.medical_results or [])
        ),
        "last_updated": max((r.created_at for r in reports), default=None),
    }
