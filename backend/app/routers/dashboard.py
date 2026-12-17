from datetime import date, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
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
from app.security import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary")
def get_dashboard_summary(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    today_str = date.today().isoformat()

    total_patients = db.query(Patient).count()
    todays_appointments = (
        db.query(Appointment)
        .filter(Appointment.appointment_date == today_str, Appointment.status != "Cancelled")
        .count()
    )
    pending_appointments = db.query(Appointment).filter(Appointment.status == "Pending").count()
    completed_appointments = db.query(Appointment).filter(Appointment.status == "Completed").count()
    scheduled_appointments = db.query(Appointment).filter(Appointment.status == "Scheduled").count()

    unpaid_bills = db.query(Bill).filter(Bill.status.in_(["Unpaid", "Partial"])).all()
    pending_bills_count = len(unpaid_bills)
    pending_bills_amount = round(sum(max(b.amount - b.paid_amount, 0.0) for b in unpaid_bills), 2)

    total_billed = round(sum(b.amount for b in db.query(Bill).all()), 2)
    total_collected = round(sum(b.paid_amount for b in db.query(Bill).all()), 2)

    pending_insurance = (
        db.query(InsuranceRecord)
        .filter(InsuranceRecord.submission_status.in_(["Pending Documents", "Submitted", "Under Review"]))
        .count()
    )
    total_documents = db.query(Document).count()
    unread_notifications = db.query(Notification).filter(Notification.is_read == False).count()  # noqa: E712

    # 7-day appointment trend (today - 3 to today + 3)
    trend = []
    for offset in range(-3, 4):
        d = (date.today() + timedelta(days=offset)).isoformat()
        day_appts = db.query(Appointment).filter(Appointment.appointment_date == d).all()
        trend.append(
            {
                "date": d,
                "label": (date.today() + timedelta(days=offset)).strftime("%a %d"),
                "total": len([a for a in day_appts if a.status != "Cancelled"]),
                "completed": len([a for a in day_appts if a.status == "Completed"]),
                "pending": len([a for a in day_appts if a.status in ("Pending", "Scheduled")]),
            }
        )

    # Department breakdown
    dept_rows = (
        db.query(Appointment.department, func.count(Appointment.id))
        .filter(Appointment.status != "Cancelled")
        .group_by(Appointment.department)
        .all()
    )
    departments = [{"department": dept, "count": count} for dept, count in dept_rows]

    # Recent activities
    recent_logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(10).all()
    activities = [
        {
            "id": log.id,
            "username": log.username,
            "action": log.action,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "details": log.details,
            "source": log.source,
            "created_at": log.created_at,
        }
        for log in recent_logs
    ]

    return {
        "kpis": {
            "total_patients": total_patients,
            "todays_appointments": todays_appointments,
            "pending_appointments": pending_appointments,
            "completed_appointments": completed_appointments,
            "scheduled_appointments": scheduled_appointments,
            "pending_bills_count": pending_bills_count,
            "pending_bills_amount": pending_bills_amount,
            "total_billed": total_billed,
            "total_collected": total_collected,
            "pending_insurance": pending_insurance,
            "total_documents": total_documents,
            "unread_notifications": unread_notifications,
        },
        "charts": {
            "appointment_trend": trend,
            "departments": departments,
            "billing_breakdown": {
                "collected": total_collected,
                "outstanding": pending_bills_amount,
            },
        },
        "recent_activities": activities,
    }
