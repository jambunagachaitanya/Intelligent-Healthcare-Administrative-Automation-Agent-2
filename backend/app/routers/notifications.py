from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Notification, User
from app.schemas import NotificationCreate, NotificationOut
from app.security import get_current_user, log_audit

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    category: str = Query(default=""),
    unread_only: bool = Query(default=False),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Notification)
    if category.strip():
        query = query.filter(Notification.category == category.strip().lower())
    if unread_only:
        query = query.filter(Notification.is_read == False)  # noqa: E712
    return query.order_by(Notification.created_at.desc(), Notification.id.desc()).all()


@router.post("", response_model=NotificationOut, status_code=status.HTTP_201_CREATED)
def create_reminder(
    payload: NotificationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = Notification(
        title=payload.title.strip(),
        message=payload.message.strip(),
        category=payload.category,
        severity=payload.severity,
        related_entity=payload.related_entity.strip(),
    )
    db.add(notif)
    log_audit(db, current_user, "CREATE_NOTIFICATION", "notification", "", f"Created reminder: {notif.title}")
    db.commit()
    db.refresh(notif)
    return notif


@router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_read(
    notification_id: int,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found.")
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif


@router.post("/read-all")
def mark_all_read(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(Notification).filter(Notification.is_read == False).update({"is_read": True})  # noqa: E712
    db.commit()
    return {"message": "All notifications marked as read."}
