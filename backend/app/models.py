from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, index=True, nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    full_name = Column(String(120), nullable=False)
    hashed_password = Column(String(256), nullable=False)
    role = Column(String(20), nullable=False, default="staff")  # 'admin' or 'staff'
    department = Column(String(80), nullable=False, default="Administration")
    is_active = Column(Boolean, default=True, nullable=False)
    reset_token = Column(String(128), nullable=True)
    reset_token_expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    id = Column(Integer, primary_key=True, index=True)
    jti = Column(String(64), unique=True, index=True, nullable=False)
    revoked_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(String(24), unique=True, index=True, nullable=False)
    full_name = Column(String(120), index=True, nullable=False)
    age = Column(Integer, nullable=False)
    contact_number = Column(String(32), nullable=False)
    email = Column(String(120), nullable=False)
    address = Column(String(255), nullable=False)
    registration_date = Column(String(20), nullable=False)  # YYYY-MM-DD
    notes = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    appointments = relationship("Appointment", back_populates="patient", cascade="all, delete-orphan")
    bills = relationship("Bill", back_populates="patient", cascade="all, delete-orphan")
    insurance_records = relationship("InsuranceRecord", back_populates="patient", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="patient")


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    appointment_id = Column(String(24), unique=True, index=True, nullable=False)
    patient_db_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    doctor_name = Column(String(120), index=True, nullable=False)
    appointment_date = Column(String(20), index=True, nullable=False)  # YYYY-MM-DD
    appointment_time = Column(String(10), index=True, nullable=False)  # HH:MM (24h)
    department = Column(String(80), index=True, nullable=False)
    status = Column(String(24), index=True, nullable=False, default="Scheduled")
    reason = Column(String(255), default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    patient = relationship("Patient", back_populates="appointments")


class Bill(Base):
    __tablename__ = "bills"

    id = Column(Integer, primary_key=True, index=True)
    bill_id = Column(String(24), unique=True, index=True, nullable=False)
    patient_db_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    description = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)
    paid_amount = Column(Float, default=0.0, nullable=False)
    status = Column(String(20), index=True, nullable=False, default="Unpaid")  # Unpaid, Partial, Paid
    due_date = Column(String(20), nullable=False)
    issued_date = Column(String(20), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    patient = relationship("Patient", back_populates="bills")


class InsuranceRecord(Base):
    __tablename__ = "insurance_records"

    id = Column(Integer, primary_key=True, index=True)
    insurance_id = Column(String(24), unique=True, index=True, nullable=False)
    patient_db_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    provider_name = Column(String(120), nullable=False)
    policy_number = Column(String(64), index=True, nullable=False)
    group_number = Column(String(64), default="", nullable=False)
    plan_type = Column(String(80), default="Standard PPO", nullable=False)
    submission_status = Column(String(32), index=True, nullable=False, default="Pending Documents")
    reviewer_notes = Column(Text, default="", nullable=False)
    reviewed_by = Column(String(64), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    patient = relationship("Patient", back_populates="insurance_records")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(String(24), unique=True, index=True, nullable=False)
    patient_db_id = Column(Integer, ForeignKey("patients.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(160), index=True, nullable=False)
    category = Column(String(64), index=True, nullable=False)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    content_type = Column(String(120), nullable=False)
    file_size = Column(Integer, nullable=False)
    extracted_text = Column(Text, default="", nullable=False)
    uploaded_by = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    patient = relationship("Patient", back_populates="documents")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(160), nullable=False)
    message = Column(String(500), nullable=False)
    category = Column(String(32), index=True, nullable=False)  # appointment, billing, insurance, reminder
    severity = Column(String(20), nullable=False, default="info")  # info, warning, urgent
    is_read = Column(Boolean, default=False, nullable=False)
    related_entity = Column(String(64), default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    username = Column(String(64), nullable=False)
    action = Column(String(80), nullable=False)
    resource_type = Column(String(40), nullable=False)
    resource_id = Column(String(64), default="", nullable=False)
    details = Column(Text, default="", nullable=False)
    source = Column(String(24), default="web", nullable=False)  # web or ai_assistant
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
