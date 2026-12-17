from datetime import date
from sqlalchemy import func
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models import Appointment, Bill, Notification, Patient, User
from app.security import log_audit


def next_business_id(db: Session, model, column, prefix: str, start: int) -> str:
    """Generate the next sequential business identifier such as PAT-1001."""
    rows = db.query(column).all()
    max_num = start - 1
    for (val,) in rows:
        if val and val.startswith(f"{prefix}-"):
            try:
                num = int(val.split("-", 1)[1])
                if num > max_num:
                    max_num = num
            except ValueError:
                continue
    return f"{prefix}-{max_num + 1}"


def resolve_patient(db: Session, patient_identifier: str) -> Patient:
    """Find a patient by business ID (e.g., PAT-1001) or raise 404."""
    cleaned = patient_identifier.strip().upper()
    patient = db.query(Patient).filter(func.upper(Patient.patient_id) == cleaned).first()
    if not patient and cleaned.isdigit():
        patient = db.query(Patient).filter(Patient.id == int(cleaned)).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient '{patient_identifier}' not found.",
        )
    return patient


def check_appointment_conflict(
    db: Session,
    doctor_name: str,
    appointment_date: str,
    appointment_time: str,
    exclude_appointment_db_id: int | None = None,
) -> Appointment | None:
    """Return an existing non-cancelled appointment if doctor, date, and time conflict."""
    query = db.query(Appointment).filter(
        func.lower(Appointment.doctor_name) == doctor_name.strip().lower(),
        Appointment.appointment_date == appointment_date.strip(),
        Appointment.appointment_time == appointment_time.strip(),
        Appointment.status != "Cancelled",
    )
    if exclude_appointment_db_id is not None:
        query = query.filter(Appointment.id != exclude_appointment_db_id)
    return query.first()


def compute_bill_status(amount: float, paid_amount: float) -> str:
    """Derive billing status consistently from billed and paid amounts."""
    if paid_amount >= amount:
        return "Paid"
    if paid_amount > 0:
        return "Partial"
    return "Unpaid"


def create_patient_record(
    db: Session,
    user: User | None,
    *,
    full_name: str,
    age: int,
    contact_number: str,
    email: str,
    address: str,
    registration_date: str | None = None,
    notes: str = "",
    source: str = "web",
) -> Patient:
    pid = next_business_id(db, Patient, Patient.patient_id, "PAT", 1001)
    patient = Patient(
        patient_id=pid,
        full_name=full_name.strip(),
        age=age,
        contact_number=contact_number.strip(),
        email=email.strip(),
        address=address.strip(),
        registration_date=registration_date or date.today().isoformat(),
        notes=notes.strip(),
    )
    db.add(patient)
    db.flush()
    log_audit(
        db,
        user,
        "CREATE_PATIENT",
        "patient",
        pid,
        f"Registered patient {patient.full_name} ({pid})",
        source=source,
    )
    db.commit()
    db.refresh(patient)
    return patient


def create_appointment_record(
    db: Session,
    user: User | None,
    *,
    patient_id: str,
    doctor_name: str,
    appointment_date: str,
    appointment_time: str,
    department: str,
    status_val: str = "Scheduled",
    reason: str = "",
    source: str = "web",
) -> Appointment:
    patient = resolve_patient(db, patient_id)
    conflict = check_appointment_conflict(db, doctor_name, appointment_date, appointment_time)
    if conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Scheduling conflict: {doctor_name} already has appointment {conflict.appointment_id} "
                f"on {appointment_date} at {appointment_time}."
            ),
        )
    apt_id = next_business_id(db, Appointment, Appointment.appointment_id, "APT", 2001)
    apt = Appointment(
        appointment_id=apt_id,
        patient_db_id=patient.id,
        doctor_name=doctor_name.strip(),
        appointment_date=appointment_date.strip(),
        appointment_time=appointment_time.strip(),
        department=department.strip(),
        status=status_val,
        reason=reason.strip(),
    )
    db.add(apt)
    db.add(
        Notification(
            title="New Appointment Scheduled",
            message=f"{apt_id} for {patient.full_name} with {apt.doctor_name} on {apt.appointment_date} at {apt.appointment_time}.",
            category="appointment",
            severity="info",
            related_entity=apt_id,
        )
    )
    log_audit(
        db,
        user,
        "SCHEDULE_APPOINTMENT",
        "appointment",
        apt_id,
        f"Scheduled {apt_id} for {patient.patient_id} with {apt.doctor_name} on {apt.appointment_date} {apt.appointment_time}",
        source=source,
    )
    db.commit()
    db.refresh(apt)
    return apt


def create_bill_record(
    db: Session,
    user: User | None,
    *,
    patient_id: str,
    description: str,
    amount: float,
    due_date: str,
    paid_amount: float = 0.0,
    issued_date: str | None = None,
    source: str = "web",
) -> Bill:
    patient = resolve_patient(db, patient_id)
    if paid_amount > amount:
        paid_amount = amount
    bill_status = compute_bill_status(amount, paid_amount)
    bill_id = next_business_id(db, Bill, Bill.bill_id, "BILL", 3001)
    bill = Bill(
        bill_id=bill_id,
        patient_db_id=patient.id,
        description=description.strip(),
        amount=round(amount, 2),
        paid_amount=round(paid_amount, 2),
        status=bill_status,
        due_date=due_date,
        issued_date=issued_date or date.today().isoformat(),
    )
    db.add(bill)
    if bill_status != "Paid":
        db.add(
            Notification(
                title="Pending Patient Bill",
                message=f"{bill_id} (${bill.amount:.2f}) created for {patient.full_name} — status: {bill_status}.",
                category="billing",
                severity="warning",
                related_entity=bill_id,
            )
        )
    log_audit(
        db,
        user,
        "CREATE_BILL",
        "bill",
        bill_id,
        f"Created bill {bill_id} (${bill.amount:.2f}) for {patient.patient_id}",
        source=source,
    )
    db.commit()
    db.refresh(bill)
    return bill
