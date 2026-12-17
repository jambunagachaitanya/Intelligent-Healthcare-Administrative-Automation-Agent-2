from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Appointment, Notification, Patient, User
from app.schemas import AppointmentCreate, AppointmentOut, AppointmentUpdate
from app.security import get_current_user, log_audit
from app.services.operations import check_appointment_conflict, create_appointment_record

router = APIRouter(prefix="/api/appointments", tags=["Appointments"])


def _to_out(a: Appointment) -> AppointmentOut:
    return AppointmentOut(
        id=a.id,
        appointment_id=a.appointment_id,
        patient_id=a.patient.patient_id,
        patient_name=a.patient.full_name,
        doctor_name=a.doctor_name,
        appointment_date=a.appointment_date,
        appointment_time=a.appointment_time,
        department=a.department,
        status=a.status,
        reason=a.reason,
        created_at=a.created_at,
        updated_at=a.updated_at,
    )


def _find_appointment(db: Session, appointment_id: str) -> Appointment:
    cleaned = appointment_id.strip().upper()
    apt = db.query(Appointment).filter(func.upper(Appointment.appointment_id) == cleaned).first()
    if not apt and cleaned.isdigit():
        apt = db.query(Appointment).filter(Appointment.id == int(cleaned)).first()
    if not apt:
        raise HTTPException(status_code=404, detail=f"Appointment '{appointment_id}' not found.")
    return apt


@router.get("", response_model=list[AppointmentOut])
def list_appointments(
    search: str = Query(default=""),
    date_filter: str = Query(default="", description="YYYY-MM-DD"),
    status_filter: str = Query(default=""),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Appointment).join(Patient)
    if date_filter.strip():
        query = query.filter(Appointment.appointment_date == date_filter.strip())
    if status_filter.strip():
        query = query.filter(func.lower(Appointment.status) == status_filter.strip().lower())
    if search.strip():
        term = f"%{search.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(Appointment.appointment_id).like(term),
                func.lower(Patient.patient_id).like(term),
                func.lower(Patient.full_name).like(term),
                func.lower(Appointment.doctor_name).like(term),
                func.lower(Appointment.department).like(term),
            )
        )
    rows = query.order_by(Appointment.appointment_date.asc(), Appointment.appointment_time.asc()).all()
    return [_to_out(a) for a in rows]


@router.post("", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def schedule_appointment(
    payload: AppointmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    apt = create_appointment_record(
        db,
        current_user,
        patient_id=payload.patient_id,
        doctor_name=payload.doctor_name,
        appointment_date=payload.appointment_date,
        appointment_time=payload.appointment_time,
        department=payload.department,
        status_val=payload.status,
        reason=payload.reason,
        source="web",
    )
    return _to_out(apt)


@router.put("/{appointment_id}", response_model=AppointmentOut)
def update_appointment(
    appointment_id: str,
    payload: AppointmentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    apt = _find_appointment(db, appointment_id)
    new_doctor = (payload.doctor_name or apt.doctor_name).strip()
    new_date = (payload.appointment_date or apt.appointment_date).strip()
    new_time = (payload.appointment_time or apt.appointment_time).strip()
    new_status = payload.status or apt.status

    if new_status != "Cancelled":
        conflict = check_appointment_conflict(
            db,
            new_doctor,
            new_date,
            new_time,
            exclude_appointment_db_id=apt.id,
        )
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Scheduling conflict: {new_doctor} already has appointment {conflict.appointment_id} "
                    f"on {new_date} at {new_time}."
                ),
            )

    changed_schedule = (
        new_doctor != apt.doctor_name
        or new_date != apt.appointment_date
        or new_time != apt.appointment_time
    )
    apt.doctor_name = new_doctor
    apt.appointment_date = new_date
    apt.appointment_time = new_time
    if payload.department is not None:
        apt.department = payload.department.strip()
    if payload.reason is not None:
        apt.reason = payload.reason.strip()
    apt.status = new_status

    if changed_schedule or payload.status == "Cancelled":
        db.add(
            Notification(
                title="Appointment Updated",
                message=f"{apt.appointment_id} ({apt.patient.full_name}) is now {apt.status} on {apt.appointment_date} at {apt.appointment_time} with {apt.doctor_name}.",
                category="appointment",
                severity="warning" if apt.status == "Cancelled" else "info",
                related_entity=apt.appointment_id,
            )
        )

    log_audit(
        db,
        current_user,
        "UPDATE_APPOINTMENT",
        "appointment",
        apt.appointment_id,
        f"Updated {apt.appointment_id}: {apt.status} on {apt.appointment_date} {apt.appointment_time} ({apt.doctor_name})",
    )
    db.commit()
    db.refresh(apt)
    return _to_out(apt)


@router.post("/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel_appointment(
    appointment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    apt = _find_appointment(db, appointment_id)
    apt.status = "Cancelled"
    db.add(
        Notification(
            title="Appointment Cancelled",
            message=f"{apt.appointment_id} for {apt.patient.full_name} on {apt.appointment_date} at {apt.appointment_time} was cancelled.",
            category="appointment",
            severity="warning",
            related_entity=apt.appointment_id,
        )
    )
    log_audit(
        db,
        current_user,
        "CANCEL_APPOINTMENT",
        "appointment",
        apt.appointment_id,
        f"Cancelled appointment {apt.appointment_id}",
    )
    db.commit()
    db.refresh(apt)
    return _to_out(apt)
