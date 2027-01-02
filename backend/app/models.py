from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.orm import relationship

from app.database import Base


# The old medical_reports table, if present from a demo deployment, is NOT
# exposed through the API. Only owner-scoped secure_medical_reports are served.
class AppUser(Base):
    __tablename__ = "app_users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(254), unique=True, index=True, nullable=False)
    password_hash = Column(String(300), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    reports = relationship("MedicalReport", back_populates="owner", cascade="all, delete-orphan")
    reset_requests = relationship("PasswordResetToken", cascade="all, delete-orphan")
    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")


class MedicalReport(Base):
    __tablename__ = "secure_medical_reports"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("app_users.id"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    total_pages = Column(Integer, nullable=False)
    total_tests_extracted = Column(Integer, default=0)
    extracted_text = Column(Text, nullable=True)
    medical_results = Column(JSON, nullable=False)
    ocr_used = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    owner = relationship("AppUser", back_populates="reports")


class PasswordResetToken(Base):
    """One-time password recovery links; raw tokens never enter the database."""
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("app_users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_digest = Column(String(64), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class UserProfile(Base):
    """Owner-scoped editable account profile; separate table avoids risky migrations."""
    __tablename__ = "user_profiles"

    user_id = Column(Integer, ForeignKey("app_users.id", ondelete="CASCADE"), primary_key=True)
    display_name = Column(String(60), nullable=False, default="")
    avatar_data = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    user = relationship("AppUser", back_populates="profile")
