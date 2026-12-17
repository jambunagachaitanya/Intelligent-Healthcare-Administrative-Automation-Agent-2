from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    Appointment,
    AuditLog,
    Bill,
    Document,
    InsuranceRecord,
    Notification,
    Patient,
    User,
)
from app.security import hash_password


def seed_database(db: Session) -> None:
    """Populate initial fictional demo data if the database is empty."""
    if db.query(User).count() > 0:
        return

    today = date.today()
    today_str = today.isoformat()
    tomorrow_str = (today + timedelta(days=1)).isoformat()
    yesterday_str = (today - timedelta(days=1)).isoformat()
    two_days_ago_str = (today - timedelta(days=2)).isoformat()
    next_week_str = (today + timedelta(days=7)).isoformat()

    # 1. Demo Users (Admin & Staff)
    admin_user = User(
        username="admin",
        email="admin@example.com",
        full_name="Dr. Elena Vance (Admin)",
        hashed_password=hash_password("Admin@123"),
        role="admin",
        department="Hospital Administration",
        is_active=True,
    )
    staff_user = User(
        username="staff",
        email="staff@example.com",
        full_name="Jordan Blake (Front Desk)",
        hashed_password=hash_password("Staff@123"),
        role="staff",
        department="Outpatient Reception",
        is_active=True,
    )
    db.add_all([admin_user, staff_user])
    db.flush()

    # 2. Fictional Patients
    patients_data = [
        ("PAT-1001", "Avery Reynolds", 34, "555-0101", "avery.reynolds@example.com", "142 Oakridge Ave, Springfield", (today - timedelta(days=30)).isoformat(), "Prefers morning appointments."),
        ("PAT-1002", "Marcus Chen", 52, "555-0102", "marcus.chen@example.com", "88 Willow Creek Rd, Springfield", (today - timedelta(days=24)).isoformat(), "Requires wheelchair-accessible room."),
        ("PAT-1003", "Priya Nair", 29, "555-0103", "priya.nair@example.com", "310 Maple Terrace, Springfield", (today - timedelta(days=18)).isoformat(), "Email billing statements preferred."),
        ("PAT-1004", "Samuel Okafor", 61, "555-0104", "samuel.okafor@example.com", "75 Cedar Lane, Springfield", (today - timedelta(days=14)).isoformat(), "Verified emergency contact on file."),
        ("PAT-1005", "Hannah Kowalski", 41, "555-0105", "hannah.k@example.com", "509 Birch Street, Springfield", (today - timedelta(days=9)).isoformat(), "Pending updated insurance card."),
        ("PAT-1006", "Mateo Alvarez", 23, "555-0106", "mateo.alvarez@example.com", "19 Pinecrest Blvd, Springfield", (today - timedelta(days=5)).isoformat(), "New outpatient registration."),
        ("PAT-1007", "Claire Beaumont", 47, "555-0107", "claire.b@example.com", "224 Elmwood Dr, Springfield", (today - timedelta(days=3)).isoformat(), "Follow-up administrative intake complete."),
        ("PAT-1008", "Noah Takahashi", 38, "555-0108", "noah.t@example.com", "601 Sunset Pkwy, Springfield", today_str, "Registered today at front desk."),
    ]
    patients: list[Patient] = []
    for pid, name, age, phone, email, addr, reg_date, notes in patients_data:
        p = Patient(
            patient_id=pid,
            full_name=name,
            age=age,
            contact_number=phone,
            email=email,
            address=addr,
            registration_date=reg_date,
            notes=notes,
        )
        patients.append(p)
    db.add_all(patients)
    db.flush()

    # 3. Fictional Appointments
    appointments_data = [
        ("APT-2001", patients[0].id, "Dr. Sarah Lin", today_str, "09:00", "General Medicine", "Completed", "Annual administrative check-in"),
        ("APT-2002", patients[1].id, "Dr. Robert Patel", today_str, "10:30", "Cardiology", "Scheduled", "Follow-up consultation"),
        ("APT-2003", patients[2].id, "Dr. Sarah Lin", today_str, "11:30", "General Medicine", "Pending", "Intake paperwork & visit"),
        ("APT-2004", patients[3].id, "Dr. Maya Brooks", today_str, "14:00", "Orthopedics", "Pending", "Post-visit administrative review"),
        ("APT-2005", patients[4].id, "Dr. Robert Patel", today_str, "15:30", "Cardiology", "Scheduled", "Routine checkup"),
        ("APT-2006", patients[5].id, "Dr. Liam Foster", tomorrow_str, "09:30", "Dermatology", "Scheduled", "Initial clinic visit"),
        ("APT-2007", patients[6].id, "Dr. Maya Brooks", tomorrow_str, "13:00", "Orthopedics", "Pending", "Schedule verification"),
        ("APT-2008", patients[7].id, "Dr. Sarah Lin", yesterday_str, "16:00", "General Medicine", "Completed", "New patient onboarding"),
        ("APT-2009", patients[0].id, "Dr. Liam Foster", two_days_ago_str, "11:00", "Dermatology", "Completed", "Consultation completed"),
        ("APT-2010", patients[2].id, "Dr. Maya Brooks", two_days_ago_str, "15:00", "Orthopedics", "Cancelled", "Rescheduled by patient"),
    ]
    for apt_id, pdb_id, doc, dt, tm, dept, st, reason in appointments_data:
        db.add(
            Appointment(
                appointment_id=apt_id,
                patient_db_id=pdb_id,
                doctor_name=doc,
                appointment_date=dt,
                appointment_time=tm,
                department=dept,
                status=st,
                reason=reason,
            )
        )

    # 4. Fictional Bills
    bills_data = [
        ("BILL-3001", patients[0].id, "Outpatient General Consultation Fee", 150.00, 150.00, "Paid", yesterday_str, two_days_ago_str),
        ("BILL-3002", patients[1].id, "Cardiology Follow-up & Diagnostic Panel", 420.00, 0.00, "Unpaid", next_week_str, today_str),
        ("BILL-3003", patients[2].id, "Clinic Intake & Lab Processing Fee", 185.00, 85.00, "Partial", next_week_str, yesterday_str),
        ("BILL-3004", patients[3].id, "Orthopedics Outpatient Assessment", 310.00, 0.00, "Unpaid", next_week_str, today_str),
        ("BILL-3005", patients[4].id, "Annual Administrative & Screening Package", 240.00, 240.00, "Paid", today_str, two_days_ago_str),
        ("BILL-3006", patients[7].id, "New Patient Registration & Consultation", 125.00, 0.00, "Unpaid", next_week_str, today_str),
    ]
    for bid, pdb_id, desc, amt, paid, st, due, issued in bills_data:
        db.add(
            Bill(
                bill_id=bid,
                patient_db_id=pdb_id,
                description=desc,
                amount=amt,
                paid_amount=paid,
                status=st,
                due_date=due,
                issued_date=issued,
            )
        )

    # 5. Fictional Insurance Records (Never auto-approved)
    insurance_data = [
        ("INS-4001", patients[0].id, "BlueHorizon Health", "BH-884120", "GRP-401", "Gold PPO", "Verified", "Policy verified manually by Admin.", "admin"),
        ("INS-4002", patients[1].id, "Aegis Care Shield", "ACS-339011", "GRP-220", "Silver HMO", "Under Review", "Awaiting secondary policy addendum.", None),
        ("INS-4003", patients[2].id, "Summit Medical Assurance", "SMA-774512", "GRP-109", "Standard PPO", "Submitted", "Forms uploaded; queued for manual verification.", None),
        ("INS-4004", patients[4].id, "Pacific Crest Insurance", "PCI-901234", "GRP-552", "Bronze EPO", "Pending Documents", "Patient asked to submit updated ID card.", None),
        ("INS-4005", patients[6].id, "BlueHorizon Health", "BH-663109", "GRP-401", "Standard PPO", "Pending Documents", "Initial policy recorded at reception.", None),
    ]
    for iid, pdb_id, prov, pol, grp, plan, st, notes, rev in insurance_data:
        db.add(
            InsuranceRecord(
                insurance_id=iid,
                patient_db_id=pdb_id,
                provider_name=prov,
                policy_number=pol,
                group_number=grp,
                plan_type=plan,
                submission_status=st,
                reviewer_notes=notes,
                reviewed_by=rev,
            )
        )

    # 6. Sample Administrative Documents
    doc1_content = (
        "MEDIADMIN CLINIC — OUTPATIENT BILLING & INTAKE PROCEDURE (SOP-2026)\n"
        "1. Patient Registration: Verify full name, age, contact number, email, and residential address.\n"
        "2. Appointment Scheduling: Confirm doctor availability to prevent overlapping time slots.\n"
        "3. Billing Workflow: Generate itemized bills on visit completion. Track Unpaid, Partial, and Paid statuses.\n"
        "4. Insurance Policy: Collect provider name and policy number. Never auto-approve insurance claims; all claims require manual verification by an authorized administrator.\n"
    )
    doc2_content = (
        "ADMINISTRATIVE REMINDER — QUARTERLY DOCUMENT AUDIT\n"
        "All reception staff must ensure uploaded intake forms and insurance policy copies are categorized correctly "
        "and linked to the corresponding Patient ID (PAT-XXXX). Missing insurance documents must remain in "
        "'Pending Documents' status until verified.\n"
    )
    doc1_file = "seed_sop_billing_intake.txt"
    doc2_file = "seed_quarterly_audit_memo.txt"
    (settings.UPLOAD_DIR / doc1_file).write_text(doc1_content, encoding="utf-8")
    (settings.UPLOAD_DIR / doc2_file).write_text(doc2_content, encoding="utf-8")

    db.add_all([
        Document(
            document_id="DOC-5001",
            patient_db_id=None,
            title="Outpatient Billing & Intake Procedure (SOP)",
            category="Administrative Memo",
            original_filename="Outpatient_Billing_Intake_SOP.txt",
            stored_filename=doc1_file,
            content_type="text/plain",
            file_size=len(doc1_content.encode("utf-8")),
            extracted_text=doc1_content,
            uploaded_by="admin",
        ),
        Document(
            document_id="DOC-5002",
            patient_db_id=patients[4].id,
            title="Insurance Verification Checklist - Hannah Kowalski",
            category="Insurance Policy",
            original_filename="Quarterly_Audit_Insurance_Memo.txt",
            stored_filename=doc2_file,
            content_type="text/plain",
            file_size=len(doc2_content.encode("utf-8")),
            extracted_text=doc2_content,
            uploaded_by="staff",
        ),
    ])

    # 7. Notifications
    db.add_all([
        Notification(
            title="Today's Pending Appointments",
            message="2 appointments (APT-2003, APT-2004) are still marked Pending for today.",
            category="appointment",
            severity="info",
            related_entity="APT-2003",
        ),
        Notification(
            title="Unpaid Bills Follow-up",
            message="3 bills (BILL-3002, BILL-3004, BILL-3006) are currently Unpaid.",
            category="billing",
            severity="warning",
            related_entity="BILL-3002",
        ),
        Notification(
            title="Insurance Verification Required",
            message="4 insurance records require document collection or manual Admin verification.",
            category="insurance",
            severity="warning",
            related_entity="INS-4002",
        ),
        Notification(
            title="Administrative Reminder",
            message="Review daily schedule conflicts before 17:00 shift handoff.",
            category="reminder",
            severity="info",
            related_entity="",
        ),
    ])

    # 8. Initial Audit Logs
    db.add_all([
        AuditLog(
            user_id=admin_user.id,
            username="admin",
            action="SYSTEM_INITIALIZED",
            resource_type="system",
            resource_id="MEDIADMIN",
            details="Initialized MediAdmin AI database with fictional demonstration records.",
            source="web",
        ),
        AuditLog(
            user_id=staff_user.id,
            username="staff",
            action="CREATE_PATIENT",
            resource_type="patient",
            resource_id="PAT-1008",
            details="Registered patient Noah Takahashi (PAT-1008) at front desk.",
            source="web",
        ),
    ])
    db.commit()
