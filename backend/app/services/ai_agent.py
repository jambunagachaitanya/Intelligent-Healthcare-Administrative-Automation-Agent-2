from datetime import date
import json
import re
import uuid
from typing import Any

from fastapi import HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Appointment, Bill, Document, InsuranceRecord, Patient, User
from app.schemas import AIChatResponse, AIConfirmRequest, ChatHistoryItem, PendingAIAction
from app.security import log_audit
from app.services.operations import (
    check_appointment_conflict,
    create_appointment_record,
    create_bill_record,
    create_patient_record,
)

CLINICAL_BLOCK_KEYWORDS = [
    "diagnose",
    "diagnosis",
    "prescribe",
    "prescription",
    "medication dosage",
    "treatment plan",
    "what disease",
    "symptoms of",
    "should i take",
    "chest pain",
    "medical advice",
    "cure for",
]


def _is_clinical_request(text: str) -> bool:
    lower = text.lower()
    return any(kw in lower for kw in CLINICAL_BLOCK_KEYWORDS)


def _gather_db_context(db: Session, message: str) -> dict[str, Any]:
    """Retrieve authorized live database facts relevant to the user's message."""
    today_str = date.today().isoformat()
    today_appts = (
        db.query(Appointment)
        .filter(Appointment.appointment_date == today_str, Appointment.status != "Cancelled")
        .order_by(Appointment.appointment_time.asc())
        .all()
    )
    pending_appts = (
        db.query(Appointment)
        .filter(Appointment.status == "Pending")
        .order_by(Appointment.appointment_date.asc(), Appointment.appointment_time.asc())
        .all()
    )
    unpaid_bills = db.query(Bill).filter(Bill.status.in_(["Unpaid", "Partial"])).all()
    pending_ins = (
        db.query(InsuranceRecord)
        .filter(InsuranceRecord.submission_status.in_(["Pending Documents", "Submitted", "Under Review"]))
        .all()
    )
    docs = db.query(Document).order_by(Document.id.desc()).limit(5).all()

    # Look for explicit patient IDs or appointment IDs in message
    pat_matches = re.findall(r"PAT-\d+", message, flags=re.IGNORECASE)
    apt_matches = re.findall(r"APT-\d+", message, flags=re.IGNORECASE)

    matched_patients = []
    for pid in pat_matches:
        p = db.query(Patient).filter(func.upper(Patient.patient_id) == pid.upper()).first()
        if p:
            matched_patients.append(p)

    # Also match by name tokens if no PAT-ID was provided
    if not matched_patients:
        words = [w for w in re.findall(r"[A-Za-z]{3,}", message) if w.lower() not in {
            "find", "patient", "show", "appointments", "appointment", "schedule", "today",
            "pending", "billing", "insurance", "document", "documents", "summarize", "help",
            "with", "for", "the", "and", "please", "doctor", "cancel", "reschedule"
        }]
        for w in words[:4]:
            found = db.query(Patient).filter(func.lower(Patient.full_name).like(f"%{w.lower()}%")).limit(3).all()
            for p in found:
                if all(mp.id != p.id for mp in matched_patients):
                    matched_patients.append(p)

    matched_appointments = []
    for aid in apt_matches:
        a = db.query(Appointment).filter(func.upper(Appointment.appointment_id) == aid.upper()).first()
        if a:
            matched_appointments.append(a)

    return {
        "today": today_str,
        "total_patients": db.query(Patient).count(),
        "today_appointments": [
            {
                "appointment_id": a.appointment_id,
                "patient_id": a.patient.patient_id,
                "patient_name": a.patient.full_name,
                "doctor_name": a.doctor_name,
                "date": a.appointment_date,
                "time": a.appointment_time,
                "department": a.department,
                "status": a.status,
            }
            for a in today_appts
        ],
        "pending_appointments": [
            {
                "appointment_id": a.appointment_id,
                "patient_id": a.patient.patient_id,
                "patient_name": a.patient.full_name,
                "doctor_name": a.doctor_name,
                "date": a.appointment_date,
                "time": a.appointment_time,
                "department": a.department,
            }
            for a in pending_appts
        ],
        "matched_patients": [
            {
                "patient_id": p.patient_id,
                "full_name": p.full_name,
                "age": p.age,
                "contact_number": p.contact_number,
                "email": p.email,
                "address": p.address,
                "registration_date": p.registration_date,
                "appointments_count": len(p.appointments),
                "unpaid_bills_count": sum(1 for b in p.bills if b.status != "Paid"),
            }
            for p in matched_patients
        ],
        "matched_appointments": [
            {
                "appointment_id": a.appointment_id,
                "patient_id": a.patient.patient_id,
                "patient_name": a.patient.full_name,
                "doctor_name": a.doctor_name,
                "date": a.appointment_date,
                "time": a.appointment_time,
                "department": a.department,
                "status": a.status,
            }
            for a in matched_appointments
        ],
        "unpaid_bills_count": len(unpaid_bills),
        "unpaid_bills_total": round(sum(max(b.amount - b.paid_amount, 0.0) for b in unpaid_bills), 2),
        "pending_insurance_count": len(pending_ins),
        "documents": [
            {
                "document_id": d.document_id,
                "title": d.title,
                "category": d.category,
                "extracted_text": d.extracted_text[:800],
            }
            for d in docs
        ],
    }


def _demo_mode_response(
    db: Session,
    message: str,
    history: list[ChatHistoryItem],
    ctx: dict[str, Any],
    fallback_reason: str = "",
) -> AIChatResponse:
    """Deterministic NLP administrative assistant used when Gemini API key is unavailable."""
    lower = message.lower()
    steps = [
        "1. Received staff administrative request",
        "2. Parsed intent using Demo Mode NLP router",
        "3. Identified administrative task",
        "4. Queried authorized SQLite database records",
    ]

    prefix = f"[Demo Mode — {fallback_reason}] " if fallback_reason else "[Demo Mode — No GEMINI_API_KEY configured] "

    # Intent 1: Cancel appointment
    apt_match = re.search(r"(APT-\d+)", message, flags=re.IGNORECASE)
    if "cancel" in lower and apt_match:
        apt_id = apt_match.group(1).upper()
        apt = db.query(Appointment).filter(func.upper(Appointment.appointment_id) == apt_id).first()
        if not apt:
            steps.append("5. Requested clarification (appointment ID not found)")
            return AIChatResponse(
                reply=f"{prefix}I could not find appointment `{apt_id}` in the database. Please verify the Appointment ID.",
                mode="demo_mode",
                model_name="demo-nlp-fallback",
                workflow_steps=steps,
            )
        steps.append("5. Prepared cancellation request for human confirmation")
        return AIChatResponse(
            reply=(
                f"{prefix}I found appointment **{apt.appointment_id}** for **{apt.patient.full_name}** "
                f"with **{apt.doctor_name}** on **{apt.appointment_date} at {apt.appointment_time}**. "
                "Please confirm below if you want me to cancel this appointment."
            ),
            mode="demo_mode",
            model_name="demo-nlp-fallback",
            workflow_steps=steps,
            pending_action=PendingAIAction(
                action_id=uuid.uuid4().hex[:10],
                action_type="cancel_appointment",
                summary=f"Cancel appointment {apt.appointment_id} ({apt.patient.full_name} on {apt.appointment_date} at {apt.appointment_time})",
                payload={"appointment_id": apt.appointment_id},
            ),
        )

    # Intent 2: Today's appointments (check before scheduling so "scheduled today" matches read-only query)
    if "today" in lower and "appointment" in lower and not re.search(r"\b(book|create|add)\b", lower):
        appts = ctx["today_appointments"]
        if not appts:
            reply = f"{prefix}There are **0** active appointments scheduled for today ({ctx['today']})."
        else:
            lines = [
                f"- **{a['appointment_id']}** | {a['time']} | {a['patient_name']} ({a['patient_id']}) with {a['doctor_name']} ({a['department']}) — `{a['status']}`"
                for a in appts
            ]
            reply = (
                f"{prefix}There are **{len(appts)}** active appointments scheduled for today ({ctx['today']}):\n"
                + "\n".join(lines)
            )
        return AIChatResponse(
            reply=reply,
            mode="demo_mode",
            model_name="demo-nlp-fallback",
            workflow_steps=steps,
            data_snapshot={"today_appointments": appts},
        )

    # Intent 3: Pending appointments
    if "pending" in lower and "appointment" in lower:
        appts = ctx["pending_appointments"]
        if not appts:
            reply = f"{prefix}There are currently **0** pending appointments."
        else:
            lines = [
                f"- **{a['appointment_id']}** | {a['date']} {a['time']} | {a['patient_name']} ({a['patient_id']}) — {a['doctor_name']} ({a['department']})"
                for a in appts
            ]
            reply = f"{prefix}Found **{len(appts)}** pending appointment(s):\n" + "\n".join(lines)
        return AIChatResponse(
            reply=reply,
            mode="demo_mode",
            model_name="demo-nlp-fallback",
            workflow_steps=steps,
            data_snapshot={"pending_appointments": appts},
        )

    # Intent 4: Schedule appointment
    is_read_question = any(q in lower for q in ["how many", "show ", "list ", "what are"])
    if not is_read_question and (
        re.search(r"\b(schedule|book)\b", lower)
        or "new appointment" in lower
        or "create appointment" in lower
    ):
        combined_text = " ".join([h.content for h in history[-4:]] + [message])
        pid_m = re.search(r"(PAT-\d+)", combined_text, flags=re.IGNORECASE)
        date_m = re.search(r"(\d{4}-\d{2}-\d{2})", combined_text)
        time_m = re.search(r"\b(\d{1,2}:\d{2})\b", combined_text)
        doc_m = re.search(r"(Dr\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", combined_text)
        dept_m = re.search(
            r"\b(General Medicine|Cardiology|Orthopedics|Dermatology|Pediatrics|Neurology)\b",
            combined_text,
            flags=re.IGNORECASE,
        )

        missing = []
        if not pid_m:
            missing.append("Patient ID (e.g., `PAT-1001`)")
        if not doc_m:
            missing.append("Doctor name (e.g., `Dr. Sarah Lin`)")
        if not date_m:
            missing.append("Date (`YYYY-MM-DD`, e.g., `" + ctx["today"] + "`)")
        if not time_m:
            missing.append("Time (`HH:MM`, e.g., `10:00`)")

        if missing:
            steps.append("5. Requested missing scheduling fields from staff")
            return AIChatResponse(
                reply=(
                    f"{prefix}I can help schedule that appointment. Before I prepare the confirmation, "
                    f"please provide the missing details:\n- " + "\n- ".join(missing)
                ),
                mode="demo_mode",
                model_name="demo-nlp-fallback",
                workflow_steps=steps,
            )

        pid = pid_m.group(1).upper()
        patient = db.query(Patient).filter(func.upper(Patient.patient_id) == pid).first()
        if not patient:
            return AIChatResponse(
                reply=f"{prefix}Patient `{pid}` was not found in the database. Please register the patient first or check the ID.",
                mode="demo_mode",
                model_name="demo-nlp-fallback",
                workflow_steps=steps,
            )

        doctor_name = doc_m.group(1).strip()
        appt_date = date_m.group(1)
        raw_time = time_m.group(1)
        appt_time = raw_time.zfill(5)
        department = dept_m.group(1).title() if dept_m else "General Medicine"

        conflict = check_appointment_conflict(db, doctor_name, appt_date, appt_time)
        if conflict:
            steps.append("5. Detected doctor scheduling conflict")
            return AIChatResponse(
                reply=(
                    f"{prefix}Scheduling conflict detected: **{doctor_name}** already has appointment "
                    f"**{conflict.appointment_id}** on **{appt_date} at {appt_time}**. Please choose a different time."
                ),
                mode="demo_mode",
                model_name="demo-nlp-fallback",
                workflow_steps=steps,
            )

        steps.append("5. All required fields verified; awaiting human confirmation")
        return AIChatResponse(
            reply=(
                f"{prefix}All details look good and **{doctor_name}** is available on **{appt_date} at {appt_time}**. "
                f"Please confirm below to schedule the appointment for **{patient.full_name} ({pid})**."
            ),
            mode="demo_mode",
            model_name="demo-nlp-fallback",
            workflow_steps=steps,
            pending_action=PendingAIAction(
                action_id=uuid.uuid4().hex[:10],
                action_type="schedule_appointment",
                summary=f"Schedule {patient.full_name} ({pid}) with {doctor_name} ({department}) on {appt_date} at {appt_time}",
                payload={
                    "patient_id": pid,
                    "doctor_name": doctor_name,
                    "appointment_date": appt_date,
                    "appointment_time": appt_time,
                    "department": department,
                    "status": "Scheduled",
                    "reason": "Scheduled via MediAdmin AI Assistant",
                },
            ),
        )

    # Intent 5: Find patient by ID or name
    if "patient" in lower or "find" in lower or re.search(r"PAT-\d+", message, flags=re.IGNORECASE):
        pts = ctx["matched_patients"]
        if not pts:
            return AIChatResponse(
                reply=(
                    f"{prefix}I could not find a matching patient record. "
                    "Please provide a valid Patient ID (e.g., `PAT-1001`) or full name."
                ),
                mode="demo_mode",
                model_name="demo-nlp-fallback",
                workflow_steps=steps + ["5. Requested valid Patient ID or name"],
            )
        lines = [
            f"- **{p['patient_id']} — {p['full_name']}** (Age {p['age']})\n"
            f"  Contact: {p['contact_number']} | Email: {p['email']}\n"
            f"  Address: {p['address']} | Registered: {p['registration_date']}\n"
            f"  Appointments: {p['appointments_count']} | Unpaid Bills: {p['unpaid_bills_count']}"
            for p in pts
        ]
        return AIChatResponse(
            reply=f"{prefix}Here is what I found in the patient registry:\n" + "\n".join(lines),
            mode="demo_mode",
            model_name="demo-nlp-fallback",
            workflow_steps=steps,
            data_snapshot={"matched_patients": pts},
        )

    # Intent 6: Explain billing procedures or unpaid bills
    if "bill" in lower or "billing" in lower or "payment" in lower:
        return AIChatResponse(
            reply=(
                f"{prefix}**MediAdmin Billing Procedures:**\n"
                "1. Create an itemized bill linked to the patient's `PAT-XXXX` ID with amount and due date.\n"
                "2. Bills start as `Unpaid` (or `Partial` if a co-pay was collected at reception).\n"
                "3. Use **Mark Paid** or **Update Payment** in the Billing module once payment is settled.\n"
                "4. Insurance verification is tracked separately and never auto-approved.\n\n"
                f"**Live Billing Snapshot:** {ctx['unpaid_bills_count']} unpaid/partial bill(s) totaling **${ctx['unpaid_bills_total']:.2f}** outstanding."
            ),
            mode="demo_mode",
            model_name="demo-nlp-fallback",
            workflow_steps=steps,
        )

    # Intent 7: Summarize documents
    if "document" in lower or "summarize" in lower or "summary" in lower:
        docs = ctx["documents"]
        if not docs:
            reply = f"{prefix}No administrative documents have been uploaded yet."
        else:
            summaries = []
            for d in docs:
                snippet = " ".join(d["extracted_text"].split())[:260]
                summaries.append(f"- **{d['document_id']} — {d['title']}** (`{d['category']}`): {snippet}...")
            reply = f"{prefix}Summary of recent administrative documents ({len(docs)} shown):\n" + "\n".join(summaries)
        return AIChatResponse(
            reply=reply,
            mode="demo_mode",
            model_name="demo-nlp-fallback",
            workflow_steps=steps,
        )

    # Default helpful administrative summary
    return AIChatResponse(
        reply=(
            f"{prefix}I can assist with hospital administrative tasks using live records "
            f"(currently **{ctx['total_patients']}** patients, **{len(ctx['today_appointments'])}** appointments today, "
            f"**{len(ctx['pending_appointments'])}** pending appointments, and **{ctx['unpaid_bills_count']}** unpaid/partial bills).\n\n"
            "Try asking:\n"
            "- *How many appointments are scheduled today?*\n"
            "- *Find patient PAT-1001*\n"
            "- *Show pending appointments*\n"
            "- *Schedule an appointment for PAT-1001 with Dr. Sarah Lin on 2026-12-18 at 10:00*\n"
            "- *Explain billing procedures*\n"
            "- *Summarize administrative documents*"
        ),
        mode="demo_mode",
        model_name="demo-nlp-fallback",
        workflow_steps=steps,
    )


def _live_gemini_response(
    db: Session,
    message: str,
    history: list[ChatHistoryItem],
    ctx: dict[str, Any],
) -> AIChatResponse:
    """Call Google Gemini API with strict grounding in SQLite data and confirmation protocol."""
    try:
        from google import genai
    except Exception as exc:
        return _demo_mode_response(db, message, history, ctx, fallback_reason=f"Gemini SDK unavailable: {exc}")

    system_prompt = (
        "You are MediAdmin AI, an administrative automation assistant for hospital and clinic staff.\n"
        "STRICT RULES:\n"
        "1. ONLY use facts present in the LIVE DATABASE CONTEXT JSON below. NEVER invent patient IDs, names, bills, or appointments.\n"
        "2. NEVER provide medical diagnoses, clinical interpretations, or treatment advice.\n"
        "3. Ask for missing information when a staff request lacks required fields (e.g., Patient ID, doctor, YYYY-MM-DD date, HH:MM time).\n"
        "4. NEVER claim you already modified records. To schedule or cancel an appointment, or create a bill, output ONLY valid JSON matching:\n"
        '{"reply": "...", "pending_action": null | {"action_type": "schedule_appointment"|"cancel_appointment"|"create_bill", "summary": "...", "payload": {...}}}\n'
        "For read-only queries, set pending_action to null.\n"
        f"LIVE DATABASE CONTEXT:\n{json.dumps(ctx, default=str)}"
    )

    history_text = "\n".join(f"{h.role.upper()}: {h.content}" for h in history[-6:])
    full_prompt = f"{system_prompt}\n\nCONVERSATION HISTORY:\n{history_text}\n\nUSER REQUEST: {message}"

    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=full_prompt,
        )
        raw_text = (response.text or "").strip()
        # Extract JSON block if wrapped in markdown fences
        cleaned = raw_text
        if "```" in cleaned:
            m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL)
            if m:
                cleaned = m.group(1)

        parsed_reply = raw_text
        pending_action = None
        try:
            data = json.loads(cleaned)
            parsed_reply = data.get("reply", raw_text)
            pa = data.get("pending_action")
            if isinstance(pa, dict) and pa.get("action_type") and isinstance(pa.get("payload"), dict):
                pending_action = PendingAIAction(
                    action_id=uuid.uuid4().hex[:10],
                    action_type=pa["action_type"],
                    summary=pa.get("summary", "Confirm administrative action"),
                    payload=pa["payload"],
                )
        except json.JSONDecodeError:
            pass

        return AIChatResponse(
            reply=parsed_reply,
            mode="live_gemini",
            model_name=settings.GEMINI_MODEL,
            workflow_steps=[
                "1. Received staff administrative request",
                f"2. Analyzed intent via Google Gemini ({settings.GEMINI_MODEL})",
                "3. Retrieved authorized SQLite database context",
                "4. Validated non-clinical administrative guardrails",
                "5. Returned grounded response" + (" with confirmation prompt" if pending_action else ""),
            ],
            pending_action=pending_action,
        )
    except Exception as exc:
        return _demo_mode_response(
            db,
            message,
            history,
            ctx,
            fallback_reason=f"Gemini API error ({type(exc).__name__}); using local fallback",
        )


def process_ai_chat(db: Session, current_user: User, message: str, history: list[ChatHistoryItem]) -> AIChatResponse:
    if _is_clinical_request(message):
        log_audit(
            db,
            current_user,
            "AI_CLINICAL_GUARDRAIL",
            "ai_assistant",
            "",
            "Blocked clinical/diagnostic query per healthcare safety guardrail.",
            source="ai_assistant",
        )
        db.commit()
        return AIChatResponse(
            reply=(
                "I cannot provide medical diagnoses, symptom evaluations, or treatment advice. "
                "MediAdmin AI is strictly an administrative automation assistant. Please consult a licensed clinician for medical guidance."
            ),
            mode="live_gemini" if settings.GEMINI_API_KEY else "demo_mode",
            model_name=settings.GEMINI_MODEL if settings.GEMINI_API_KEY else "demo-nlp-fallback",
            workflow_steps=[
                "1. Received staff request",
                "2. Clinical safety guardrail triggered",
                "3. Declined medical advice and logged event",
            ],
        )

    ctx = _gather_db_context(db, message)
    if settings.GEMINI_API_KEY:
        result = _live_gemini_response(db, message, history, ctx)
    else:
        result = _demo_mode_response(db, message, history, ctx)

    log_audit(
        db,
        current_user,
        "AI_CHAT_QUERY",
        "ai_assistant",
        result.mode,
        f"Query: {message[:120]}",
        source="ai_assistant",
    )
    db.commit()
    return result


def execute_confirmed_ai_action(db: Session, current_user: User, req: AIConfirmRequest) -> dict[str, Any]:
    if not req.approved:
        log_audit(
            db,
            current_user,
            "AI_ACTION_REJECTED",
            "ai_assistant",
            req.action_type,
            f"Staff cancelled proposed action {req.action_type}",
            source="ai_assistant",
        )
        db.commit()
        return {"status": "cancelled", "message": "Action cancelled by staff. No database changes were made."}

    p = req.payload
    if req.action_type == "schedule_appointment":
        apt = create_appointment_record(
            db,
            current_user,
            patient_id=str(p.get("patient_id", "")),
            doctor_name=str(p.get("doctor_name", "")),
            appointment_date=str(p.get("appointment_date", "")),
            appointment_time=str(p.get("appointment_time", "")),
            department=str(p.get("department", "General Medicine")),
            status_val=str(p.get("status", "Scheduled")),
            reason=str(p.get("reason", "Scheduled via AI Assistant")),
            source="ai_assistant",
        )
        return {
            "status": "executed",
            "message": f"Appointment {apt.appointment_id} scheduled for {apt.patient.full_name} with {apt.doctor_name} on {apt.appointment_date} at {apt.appointment_time}.",
            "record_id": apt.appointment_id,
        }

    if req.action_type == "cancel_appointment":
        apt_id = str(p.get("appointment_id", "")).strip().upper()
        apt = db.query(Appointment).filter(func.upper(Appointment.appointment_id) == apt_id).first()
        if not apt:
            raise HTTPException(status_code=404, detail=f"Appointment {apt_id} not found.")
        apt.status = "Cancelled"
        log_audit(
            db,
            current_user,
            "CANCEL_APPOINTMENT",
            "appointment",
            apt.appointment_id,
            f"Cancelled appointment {apt.appointment_id} via AI confirmation",
            source="ai_assistant",
        )
        db.commit()
        return {"status": "executed", "message": f"Appointment {apt.appointment_id} has been cancelled.", "record_id": apt.appointment_id}

    if req.action_type == "reschedule_appointment":
        apt_id = str(p.get("appointment_id", "")).strip().upper()
        apt = db.query(Appointment).filter(func.upper(Appointment.appointment_id) == apt_id).first()
        if not apt:
            raise HTTPException(status_code=404, detail=f"Appointment {apt_id} not found.")
        new_date = str(p.get("appointment_date", apt.appointment_date))
        new_time = str(p.get("appointment_time", apt.appointment_time))
        new_doc = str(p.get("doctor_name", apt.doctor_name))
        conflict = check_appointment_conflict(db, new_doc, new_date, new_time, exclude_appointment_db_id=apt.id)
        if conflict:
            raise HTTPException(status_code=409, detail=f"Conflict with {conflict.appointment_id} on {new_date} at {new_time}.")
        apt.appointment_date = new_date
        apt.appointment_time = new_time
        apt.doctor_name = new_doc
        log_audit(
            db,
            current_user,
            "RESCHEDULE_APPOINTMENT",
            "appointment",
            apt.appointment_id,
            f"Rescheduled {apt.appointment_id} to {new_date} {new_time} ({new_doc})",
            source="ai_assistant",
        )
        db.commit()
        return {"status": "executed", "message": f"Appointment {apt.appointment_id} rescheduled to {new_date} at {new_time}.", "record_id": apt.appointment_id}

    if req.action_type == "register_patient":
        patient = create_patient_record(
            db,
            current_user,
            full_name=str(p.get("full_name", "")),
            age=int(p.get("age", 30)),
            contact_number=str(p.get("contact_number", "")),
            email=str(p.get("email", "")),
            address=str(p.get("address", "")),
            notes=str(p.get("notes", "")),
            source="ai_assistant",
        )
        return {"status": "executed", "message": f"Patient {patient.full_name} registered as {patient.patient_id}.", "record_id": patient.patient_id}

    if req.action_type == "create_bill":
        bill = create_bill_record(
            db,
            current_user,
            patient_id=str(p.get("patient_id", "")),
            description=str(p.get("description", "Clinic Administrative Service")),
            amount=float(p.get("amount", 0)),
            due_date=str(p.get("due_date", date.today().isoformat())),
            paid_amount=float(p.get("paid_amount", 0)),
            source="ai_assistant",
        )
        return {"status": "executed", "message": f"Bill {bill.bill_id} (${bill.amount:.2f}) created for {bill.patient.patient_id}.", "record_id": bill.bill_id}

    raise HTTPException(status_code=400, detail=f"Unsupported AI action '{req.action_type}'.")
