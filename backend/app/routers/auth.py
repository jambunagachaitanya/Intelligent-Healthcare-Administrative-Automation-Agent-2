from datetime import datetime, timedelta, timezone
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, RevokedToken, User
from app.schemas import (
    AuthResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    UserLogin,
    UserOut,
    UserRegister,
    UserRoleUpdate,
)
from app.security import (
    create_access_token,
    decode_token,
    get_current_user,
    hash_password,
    log_audit,
    require_admin,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
optional_bearer = HTTPBearer(auto_error=False)


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    if db.query(User).filter(func.lower(User.username) == payload.username.lower()).first():
        raise HTTPException(status_code=400, detail="Username is already registered.")
    if db.query(User).filter(func.lower(User.email) == payload.email.lower()).first():
        raise HTTPException(status_code=400, detail="Email address is already registered.")

    user = User(
        username=payload.username.lower(),
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role=payload.role,
        department=payload.department.strip() or "Front Desk",
        is_active=True,
    )
    db.add(user)
    db.flush()
    log_audit(db, user, "USER_REGISTER", "user", str(user.id), f"Registered {user.role} account '{user.username}'")
    db.commit()
    db.refresh(user)
    token, _ = create_access_token(user)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    identifier = payload.username_or_email.strip().lower()
    user = (
        db.query(User)
        .filter((func.lower(User.username) == identifier) | (func.lower(User.email) == identifier))
        .first()
    )
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username/email or password.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account has been deactivated.")

    token, _ = create_access_token(user)
    log_audit(db, user, "USER_LOGIN", "user", str(user.id), f"Signed in ({user.role})")
    db.commit()
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(optional_bearer),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if credentials:
        payload = decode_token(credentials.credentials)
        jti = payload.get("jti")
        if jti and not db.query(RevokedToken).filter(RevokedToken.jti == jti).first():
            db.add(RevokedToken(jti=jti))
    log_audit(db, current_user, "USER_LOGOUT", "user", str(current_user.id), "User signed out")
    db.commit()
    return {"message": "Successfully logged out."}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(func.lower(User.email) == payload.email.lower()).first()
    if not user:
        # Return generic success message to avoid leaking account existence, while still signaling demo notice
        return {
            "message": "If an account with that email exists, a password reset token has been generated.",
            "demo_reset_token": None,
        }
    token = secrets.token_urlsafe(12)
    user.reset_token = token
    user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
    log_audit(db, user, "FORGOT_PASSWORD_REQUEST", "user", str(user.id), "Requested password reset token")
    db.commit()
    return {
        "message": "Password reset token generated. (Demo environment displays token below because no SMTP server is configured.)",
        "demo_reset_token": token,
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(func.lower(User.email) == payload.email.lower()).first()
    if not user or not user.reset_token or user.reset_token != payload.reset_token.strip():
        raise HTTPException(status_code=400, detail="Invalid email or reset token.")
    expires = user.reset_token_expires_at
    if expires:
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Reset token has expired.")
    user.hashed_password = hash_password(payload.new_password)
    user.reset_token = None
    user.reset_token_expires_at = None
    log_audit(db, user, "PASSWORD_RESET", "user", str(user.id), "Password reset completed")
    db.commit()
    return {"message": "Password has been reset successfully. You may now sign in."}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    current_user.hashed_password = hash_password(payload.new_password)
    log_audit(db, current_user, "CHANGE_PASSWORD", "user", str(current_user.id), "Updated account password")
    db.commit()
    return {"message": "Password updated successfully."}


@router.get("/users", response_model=list[UserOut])
def list_users(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return db.query(User).order_by(User.id.asc()).all()


@router.patch("/users/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.id == admin_user.id and payload.role != "admin":
        raise HTTPException(status_code=400, detail="You cannot remove your own admin role.")
    target.role = payload.role
    if payload.is_active is not None:
        if target.id == admin_user.id and not payload.is_active:
            raise HTTPException(status_code=400, detail="You cannot deactivate your own account.")
        target.is_active = payload.is_active
    log_audit(
        db,
        admin_user,
        "UPDATE_USER_ROLE",
        "user",
        str(target.id),
        f"Updated {target.username}: role={target.role}, active={target.is_active}",
    )
    db.commit()
    db.refresh(target)
    return target


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog).order_by(AuditLog.created_at.desc())
    if current_user.role != "admin":
        query = query.filter(AuditLog.user_id == current_user.id)
    logs = query.limit(min(limit, 200)).all()
    return [
        {
            "id": l.id,
            "username": l.username,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "details": l.details,
            "source": l.source,
            "created_at": l.created_at,
        }
        for l in logs
    ]
