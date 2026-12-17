from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


# --- Auth & Users ---
class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)
    role: Literal["admin", "staff"] = "staff"
    department: str = Field(default="Front Desk", max_length=80)

    @field_validator("username")
    @classmethod
    def clean_username(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not cleaned.replace("_", "").replace(".", "").isalnum():
            raise ValueError("Username may only contain letters, numbers, underscores, and dots.")
        return cleaned


class UserLogin(BaseModel):
    username_or_email: str = Field(..., min_length=2)
    password: str = Field(..., min_length=1)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    reset_token: str = Field(..., min_length=6)
    new_password: str = Field(..., min_length=6, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6, max_length=128)


class UserRoleUpdate(BaseModel):
    role: Literal["admin", "staff"]
    is_active: Optional[bool] = None


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    role: str
    department: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Patients ---
class PatientCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    age: int = Field(..., ge=0, le=130)
    contact_number: str = Field(..., min_length=5, max_length=32)
    email: EmailStr
    address: str = Field(..., min_length=3, max_length=255)
    registration_date: Optional[str] = None
    notes: str = Field(default="", max_length=1000)


class PatientUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    age: Optional[int] = Field(None, ge=0, le=130)
    contact_number: Optional[str] = Field(None, min_length=5, max_length=32)
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(None, min_length=3, max_length=255)
    notes: Optional[str] = Field(None, max_length=1000)


class PatientOut(BaseModel):
    id: int
    patient_id: str
    full_name: str
    age: int
    contact_number: str
    email: str
    address: str
    registration_date: str
    notes: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Appointments ---
AppointmentStatus = Literal["Scheduled", "Pending", "Completed", "Cancelled"]


class AppointmentCreate(BaseModel):
    patient_id: str = Field(..., description="Patient business ID such as PAT-1001")
    doctor_name: str = Field(..., min_length=2, max_length=120)
    appointment_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    appointment_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    department: str = Field(..., min_length=2, max_length=80)
    status: AppointmentStatus = "Scheduled"
    reason: str = Field(default="", max_length=255)


class AppointmentUpdate(BaseModel):
    doctor_name: Optional[str] = Field(None, min_length=2, max_length=120)
    appointment_date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    appointment_time: Optional[str] = Field(None, pattern=r"^\d{2}:\d{2}$")
    department: Optional[str] = Field(None, min_length=2, max_length=80)
    status: Optional[AppointmentStatus] = None
    reason: Optional[str] = Field(None, max_length=255)


class AppointmentOut(BaseModel):
    id: int
    appointment_id: str
    patient_id: str
    patient_name: str
    doctor_name: str
    appointment_date: str
    appointment_time: str
    department: str
    status: str
    reason: str
    created_at: datetime
    updated_at: datetime


# --- Billing ---
BillStatus = Literal["Unpaid", "Partial", "Paid"]


class BillCreate(BaseModel):
    patient_id: str
    description: str = Field(..., min_length=3, max_length=255)
    amount: float = Field(..., gt=0)
    paid_amount: float = Field(default=0.0, ge=0)
    due_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    issued_date: Optional[str] = None


class BillUpdate(BaseModel):
    description: Optional[str] = Field(None, min_length=3, max_length=255)
    amount: Optional[float] = Field(None, gt=0)
    paid_amount: Optional[float] = Field(None, ge=0)
    status: Optional[BillStatus] = None
    due_date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class BillOut(BaseModel):
    id: int
    bill_id: str
    patient_id: str
    patient_name: str
    description: str
    amount: float
    paid_amount: float
    status: str
    due_date: str
    issued_date: str
    created_at: datetime


# --- Insurance ---
InsuranceStatus = Literal["Pending Documents", "Submitted", "Under Review", "Verified", "Rejected"]


class InsuranceCreate(BaseModel):
    patient_id: str
    provider_name: str = Field(..., min_length=2, max_length=120)
    policy_number: str = Field(..., min_length=3, max_length=64)
    group_number: str = Field(default="", max_length=64)
    plan_type: str = Field(default="Standard PPO", max_length=80)
    submission_status: Literal["Pending Documents", "Submitted", "Under Review"] = "Pending Documents"
    reviewer_notes: str = Field(default="", max_length=500)


class InsuranceUpdate(BaseModel):
    provider_name: Optional[str] = Field(None, min_length=2, max_length=120)
    policy_number: Optional[str] = Field(None, min_length=3, max_length=64)
    group_number: Optional[str] = Field(None, max_length=64)
    plan_type: Optional[str] = Field(None, max_length=80)
    submission_status: Optional[InsuranceStatus] = None
    reviewer_notes: Optional[str] = Field(None, max_length=500)


class InsuranceOut(BaseModel):
    id: int
    insurance_id: str
    patient_id: str
    patient_name: str
    provider_name: str
    policy_number: str
    group_number: str
    plan_type: str
    submission_status: str
    reviewer_notes: str
    reviewed_by: Optional[str]
    reviewed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


# --- Documents ---
class DocumentOut(BaseModel):
    id: int
    document_id: str
    patient_id: Optional[str]
    patient_name: Optional[str]
    title: str
    category: str
    original_filename: str
    content_type: str
    file_size: int
    extracted_text: str
    uploaded_by: str
    created_at: datetime


# --- Notifications ---
class NotificationCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    message: str = Field(..., min_length=2, max_length=500)
    category: Literal["appointment", "billing", "insurance", "reminder"] = "reminder"
    severity: Literal["info", "warning", "urgent"] = "info"
    related_entity: str = ""


class NotificationOut(BaseModel):
    id: int
    title: str
    message: str
    category: str
    severity: str
    is_read: bool
    related_entity: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- AI Assistant ---
class ChatHistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class AIChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    history: list[ChatHistoryItem] = Field(default_factory=list)


class PendingAIAction(BaseModel):
    action_id: str
    action_type: Literal[
        "schedule_appointment",
        "reschedule_appointment",
        "cancel_appointment",
        "register_patient",
        "create_bill",
    ]
    summary: str
    payload: dict[str, Any]


class AIChatResponse(BaseModel):
    reply: str
    mode: Literal["live_gemini", "demo_mode"]
    model_name: str
    workflow_steps: list[str]
    pending_action: Optional[PendingAIAction] = None
    data_snapshot: Optional[dict[str, Any]] = None


class AIConfirmRequest(BaseModel):
    action_type: Literal[
        "schedule_appointment",
        "reschedule_appointment",
        "cancel_appointment",
        "register_patient",
        "create_bill",
    ]
    payload: dict[str, Any]
    approved: bool = True
