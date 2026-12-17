from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Bill, Patient, User
from app.schemas import BillCreate, BillOut, BillUpdate
from app.security import get_current_user, log_audit
from app.services.operations import compute_bill_status, create_bill_record

router = APIRouter(prefix="/api/billing", tags=["Billing"])


def _to_out(b: Bill) -> BillOut:
    return BillOut(
        id=b.id,
        bill_id=b.bill_id,
        patient_id=b.patient.patient_id,
        patient_name=b.patient.full_name,
        description=b.description,
        amount=b.amount,
        paid_amount=b.paid_amount,
        status=b.status,
        due_date=b.due_date,
        issued_date=b.issued_date,
        created_at=b.created_at,
    )


def _find_bill(db: Session, bill_id: str) -> Bill:
    cleaned = bill_id.strip().upper()
    bill = db.query(Bill).filter(func.upper(Bill.bill_id) == cleaned).first()
    if not bill and cleaned.isdigit():
        bill = db.query(Bill).filter(Bill.id == int(cleaned)).first()
    if not bill:
        raise HTTPException(status_code=404, detail=f"Bill '{bill_id}' not found.")
    return bill


@router.get("/summary")
def billing_summary(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bills = db.query(Bill).all()
    total_billed = round(sum(b.amount for b in bills), 2)
    total_collected = round(sum(b.paid_amount for b in bills), 2)
    total_outstanding = round(sum(max(b.amount - b.paid_amount, 0.0) for b in bills), 2)
    return {
        "total_bills": len(bills),
        "total_billed": total_billed,
        "total_collected": total_collected,
        "total_outstanding": total_outstanding,
        "paid_count": sum(1 for b in bills if b.status == "Paid"),
        "partial_count": sum(1 for b in bills if b.status == "Partial"),
        "unpaid_count": sum(1 for b in bills if b.status == "Unpaid"),
    }


@router.get("", response_model=list[BillOut])
def list_bills(
    search: str = Query(default="", description="Search by patient ID, bill ID, or patient name"),
    status_filter: str = Query(default=""),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Bill).join(Patient)
    if status_filter.strip():
        query = query.filter(func.lower(Bill.status) == status_filter.strip().lower())
    if search.strip():
        term = f"%{search.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(Bill.bill_id).like(term),
                func.lower(Patient.patient_id).like(term),
                func.lower(Patient.full_name).like(term),
                func.lower(Bill.description).like(term),
            )
        )
    rows = query.order_by(Bill.id.desc()).all()
    return [_to_out(b) for b in rows]


@router.post("", response_model=BillOut, status_code=status.HTTP_201_CREATED)
def create_bill(
    payload: BillCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bill = create_bill_record(
        db,
        current_user,
        patient_id=payload.patient_id,
        description=payload.description,
        amount=payload.amount,
        due_date=payload.due_date,
        paid_amount=payload.paid_amount,
        issued_date=payload.issued_date,
        source="web",
    )
    return _to_out(bill)


@router.put("/{bill_id}", response_model=BillOut)
def update_bill(
    bill_id: str,
    payload: BillUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bill = _find_bill(db, bill_id)
    if payload.description is not None:
        bill.description = payload.description.strip()
    if payload.amount is not None:
        bill.amount = round(payload.amount, 2)
    if payload.paid_amount is not None:
        bill.paid_amount = round(min(payload.paid_amount, bill.amount), 2)
    if payload.due_date is not None:
        bill.due_date = payload.due_date

    if payload.status == "Paid":
        bill.paid_amount = bill.amount
        bill.status = "Paid"
    elif payload.status is not None:
        bill.status = payload.status
    else:
        bill.status = compute_bill_status(bill.amount, bill.paid_amount)

    log_audit(
        db,
        current_user,
        "UPDATE_BILL",
        "bill",
        bill.bill_id,
        f"Updated bill {bill.bill_id}: status={bill.status}, paid=${bill.paid_amount:.2f}/${bill.amount:.2f}",
    )
    db.commit()
    db.refresh(bill)
    return _to_out(bill)


@router.post("/{bill_id}/mark-paid", response_model=BillOut)
def mark_bill_paid(
    bill_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bill = _find_bill(db, bill_id)
    bill.paid_amount = bill.amount
    bill.status = "Paid"
    log_audit(
        db,
        current_user,
        "MARK_BILL_PAID",
        "bill",
        bill.bill_id,
        f"Marked {bill.bill_id} as Paid (${bill.amount:.2f})",
    )
    db.commit()
    db.refresh(bill)
    return _to_out(bill)
