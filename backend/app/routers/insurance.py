from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import InsuranceRecord, Notification, Patient, User
from app.schemas import InsuranceCreate, InsuranceOut, InsuranceUpdate
from app.security import get_current_user, log_audit
from app.services.operations import next_business_id, resolve_patient

router = APIRouter(prefix="/api/insurance", tags=["Insurance"])


def _to_out(rec: InsuranceRecord) -> InsuranceOut:
    return InsuranceOut(
        id=rec.id,
        insurance_id=rec.insurance_id,
        patient_id=rec.patient.patient_id,
        patient_name=rec.patient.full_name,
        provider_name=rec.provider_name,
        policy_number=rec.policy_number,
        group_number=rec.group_number,
        plan_type=rec.plan_type,
        submission_status=rec.submission_status,
        reviewer_notes=rec.reviewer_notes,
        reviewed_by=rec.reviewed_by,
        reviewed_at=rec.reviewed_at,
        created_at=rec.created_at,
        updated_at=rec.updated_at,
    )


def _find_insurance(db: Session, insurance_id: str) -> InsuranceRecord:
    cleaned = insurance_id.strip().upper()
    rec = db.query(InsuranceRecord).filter(func.upper(InsuranceRecord.insurance_id) == cleaned).first()
    if not rec and cleaned.isdigit():
        rec = db.query(InsuranceRecord).filter(InsuranceRecord.id == int(cleaned)).first()
    if not rec:
        raise HTTPException(status_code=404, detail=f"Insurance record '{insurance_id}' not found.")
    return rec


@router.get("", response_model=list[InsuranceOut])
def list_insurance(
    search: str = Query(default=""),
    status_filter: str = Query(default=""),
    pending_only: bool = Query(default=False),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(InsuranceRecord).join(Patient)
    if pending_only:
        query = query.filter(
            InsuranceRecord.submission_status.in_(["Pending Documents", "Submitted", "Under Review"])
        )
    elif status_filter.strip():
        query = query.filter(func.lower(InsuranceRecord.submission_status) == status_filter.strip().lower())

    if search.strip():
        term = f"%{search.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(InsuranceRecord.insurance_id).like(term),
                func.lower(Patient.patient_id).like(term),
                func.lower(Patient.full_name).like(term),
                func.lower(InsuranceRecord.provider_name).like(term),
                func.lower(InsuranceRecord.policy_number).like(term),
            )
        )
    rows = query.order_by(InsuranceRecord.id.desc()).all()
    return [_to_out(r) for r in rows]


@router.post("", response_model=InsuranceOut, status_code=status.HTTP_201_CREATED)
def create_insurance_record(
    payload: InsuranceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Collect insurance info. Claims/policies are never auto-approved on creation."""
    patient = resolve_patient(db, payload.patient_id)
    ins_id = next_business_id(db, InsuranceRecord, InsuranceRecord.insurance_id, "INS", 4001)
    rec = InsuranceRecord(
        insurance_id=ins_id,
        patient_db_id=patient.id,
        provider_name=payload.provider_name.strip(),
        policy_number=payload.policy_number.strip(),
        group_number=payload.group_number.strip(),
        plan_type=payload.plan_type.strip() or "Standard PPO",
        submission_status=payload.submission_status,  # Never Verified/Approved automatically
        reviewer_notes=payload.reviewer_notes.strip(),
    )
    db.add(rec)
    db.add(
        Notification(
            title="Insurance Record Pending Verification",
            message=f"{ins_id} ({payload.provider_name}) added for {patient.full_name} — status: {rec.submission_status}.",
            category="insurance",
            severity="info",
            related_entity=ins_id,
        )
    )
    log_audit(
        db,
        current_user,
        "CREATE_INSURANCE",
        "insurance",
        ins_id,
        f"Collected insurance {ins_id} ({rec.provider_name}) for {patient.patient_id} [{rec.submission_status}]",
    )
    db.commit()
    db.refresh(rec)
    return _to_out(rec)


@router.put("/{insurance_id}", response_model=InsuranceOut)
def update_insurance_record(
    insurance_id: str,
    payload: InsuranceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = _find_insurance(db, insurance_id)
    if payload.submission_status in ("Verified", "Rejected") and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an administrator can manually mark an insurance record as Verified or Rejected.",
        )

    if payload.provider_name is not None:
        rec.provider_name = payload.provider_name.strip()
    if payload.policy_number is not None:
        rec.policy_number = payload.policy_number.strip()
    if payload.group_number is not None:
        rec.group_number = payload.group_number.strip()
    if payload.plan_type is not None:
        rec.plan_type = payload.plan_type.strip()
    if payload.reviewer_notes is not None:
        rec.reviewer_notes = payload.reviewer_notes.strip()
    if payload.submission_status is not None:
        rec.submission_status = payload.submission_status
        if payload.submission_status in ("Verified", "Rejected"):
            rec.reviewed_by = current_user.username
            rec.reviewed_at = datetime.now(timezone.utc)

    log_audit(
        db,
        current_user,
        "UPDATE_INSURANCE",
        "insurance",
        rec.insurance_id,
        f"Updated insurance {rec.insurance_id}: status={rec.submission_status}",
    )
    db.commit()
    db.refresh(rec)
    return _to_out(rec)
