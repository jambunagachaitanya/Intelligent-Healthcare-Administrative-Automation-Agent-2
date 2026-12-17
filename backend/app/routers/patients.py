from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Patient, User
from app.schemas import PatientCreate, PatientOut, PatientUpdate
from app.security import get_current_user, log_audit
from app.services.operations import create_patient_record, resolve_patient

router = APIRouter(prefix="/api/patients", tags=["Patients"])


@router.get("", response_model=list[PatientOut])
def list_patients(
    search: str = Query(default="", description="Filter by patient name, ID, email, or phone"),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Patient)
    if search.strip():
        term = f"%{search.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(Patient.patient_id).like(term),
                func.lower(Patient.full_name).like(term),
                func.lower(Patient.email).like(term),
                func.lower(Patient.contact_number).like(term),
            )
        )
    return query.order_by(Patient.id.desc()).all()


@router.post("", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
def register_patient(
    payload: PatientCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_patient_record(
        db,
        current_user,
        full_name=payload.full_name,
        age=payload.age,
        contact_number=payload.contact_number,
        email=payload.email,
        address=payload.address,
        registration_date=payload.registration_date,
        notes=payload.notes,
        source="web",
    )


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(
    patient_id: str,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return resolve_patient(db, patient_id)


@router.get("/{patient_id}/history")
def get_patient_history(
    patient_id: str,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_patient(db, patient_id)
    return {
        "patient": PatientOut.model_validate(patient),
        "appointments": [
            {
                "appointment_id": a.appointment_id,
                "doctor_name": a.doctor_name,
                "appointment_date": a.appointment_date,
                "appointment_time": a.appointment_time,
                "department": a.department,
                "status": a.status,
                "reason": a.reason,
            }
            for a in sorted(patient.appointments, key=lambda x: (x.appointment_date, x.appointment_time), reverse=True)
        ],
        "bills": [
            {
                "bill_id": b.bill_id,
                "description": b.description,
                "amount": b.amount,
                "paid_amount": b.paid_amount,
                "status": b.status,
                "due_date": b.due_date,
                "issued_date": b.issued_date,
            }
            for b in sorted(patient.bills, key=lambda x: x.id, reverse=True)
        ],
        "insurance": [
            {
                "insurance_id": ins.insurance_id,
                "provider_name": ins.provider_name,
                "policy_number": ins.policy_number,
                "submission_status": ins.submission_status,
                "reviewer_notes": ins.reviewer_notes,
            }
            for ins in patient.insurance_records
        ],
        "documents": [
            {
                "document_id": d.document_id,
                "title": d.title,
                "category": d.category,
                "original_filename": d.original_filename,
                "created_at": d.created_at,
            }
            for d in patient.documents
        ],
    }


@router.put("/{patient_id}", response_model=PatientOut)
def update_patient(
    patient_id: str,
    payload: PatientUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_patient(db, patient_id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(patient, field, value.strip() if isinstance(value, str) else value)
    log_audit(
        db,
        current_user,
        "UPDATE_PATIENT",
        "patient",
        patient.patient_id,
        f"Updated patient details for {patient.full_name}",
    )
    db.commit()
    db.refresh(patient)
    return patient


@router.delete("/{patient_id}")
def delete_patient(
    patient_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only administrators can delete patient records.")
    patient = resolve_patient(db, patient_id)
    pid = patient.patient_id
    name = patient.full_name
    db.delete(patient)
    log_audit(db, current_user, "DELETE_PATIENT", "patient", pid, f"Deleted patient {name} ({pid})")
    db.commit()
    return {"message": f"Patient {pid} deleted."}
