import io
from pathlib import Path
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Document, Patient, User
from app.schemas import DocumentOut
from app.security import get_current_user, log_audit
from app.services.operations import next_business_id, resolve_patient

router = APIRouter(prefix="/api/documents", tags=["Documents"])


def _extract_text(filename: str, raw_bytes: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext in {".txt", ".md", ".csv", ".json"}:
        return raw_bytes.decode("utf-8", errors="replace")[:15000]
    if ext == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(raw_bytes))
            pages = [page.extract_text() or "" for page in reader.pages[:15]]
            extracted = "\n".join(pages).strip()
            return extracted[:15000] if extracted else "[PDF contains no selectable text]"
        except Exception as exc:
            return f"[Could not extract PDF text: {exc}]"
    return "[Binary image/document stored securely — text extraction not applicable]"


def _to_out(doc: Document) -> DocumentOut:
    return DocumentOut(
        id=doc.id,
        document_id=doc.document_id,
        patient_id=doc.patient.patient_id if doc.patient else None,
        patient_name=doc.patient.full_name if doc.patient else None,
        title=doc.title,
        category=doc.category,
        original_filename=doc.original_filename,
        content_type=doc.content_type,
        file_size=doc.file_size,
        extracted_text=doc.extracted_text,
        uploaded_by=doc.uploaded_by,
        created_at=doc.created_at,
    )


def _find_doc(db: Session, document_id: str) -> Document:
    cleaned = document_id.strip().upper()
    doc = db.query(Document).filter(func.upper(Document.document_id) == cleaned).first()
    if not doc and cleaned.isdigit():
        doc = db.query(Document).filter(Document.id == int(cleaned)).first()
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document '{document_id}' not found.")
    return doc


@router.get("", response_model=list[DocumentOut])
def list_documents(
    search: str = Query(default=""),
    category: str = Query(default=""),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Document).outerjoin(Patient)
    if category.strip():
        query = query.filter(func.lower(Document.category) == category.strip().lower())
    if search.strip():
        term = f"%{search.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(Document.document_id).like(term),
                func.lower(Document.title).like(term),
                func.lower(Document.category).like(term),
                func.lower(Document.original_filename).like(term),
                func.lower(Document.extracted_text).like(term),
                func.lower(Patient.patient_id).like(term),
                func.lower(Patient.full_name).like(term),
            )
        )
    rows = query.order_by(Document.id.desc()).all()
    return [_to_out(d) for d in rows]


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    category: str = Form("Administrative Memo"),
    patient_id: str = Form(""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    original_name = Path(file.filename or "upload.txt").name
    ext = Path(original_name).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(settings.ALLOWED_EXTENSIONS))}",
        )

    raw_bytes = await file.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(raw_bytes) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="File exceeds maximum 5 MB upload limit.")

    patient_db_id = None
    if patient_id.strip():
        patient = resolve_patient(db, patient_id)
        patient_db_id = patient.id

    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest_path = settings.UPLOAD_DIR / stored_name
    dest_path.write_bytes(raw_bytes)

    extracted = _extract_text(original_name, raw_bytes)
    doc_id = next_business_id(db, Document, Document.document_id, "DOC", 5001)
    doc = Document(
        document_id=doc_id,
        patient_db_id=patient_db_id,
        title=title.strip(),
        category=category.strip(),
        original_filename=original_name,
        stored_filename=stored_name,
        content_type=file.content_type or "application/octet-stream",
        file_size=len(raw_bytes),
        extracted_text=extracted,
        uploaded_by=current_user.username,
    )
    db.add(doc)
    log_audit(
        db,
        current_user,
        "UPLOAD_DOCUMENT",
        "document",
        doc_id,
        f"Uploaded document '{doc.title}' ({original_name}, {len(raw_bytes)} bytes)",
    )
    db.commit()
    db.refresh(doc)
    return _to_out(doc)


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: str,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _to_out(_find_doc(db, document_id))


@router.get("/{document_id}/download")
def download_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = _find_doc(db, document_id)
    file_path = settings.UPLOAD_DIR / doc.stored_filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Stored file not found on server.")
    log_audit(db, current_user, "DOWNLOAD_DOCUMENT", "document", doc.document_id, f"Downloaded {doc.original_filename}")
    db.commit()
    return FileResponse(
        path=file_path,
        media_type=doc.content_type,
        filename=doc.original_filename,
    )


@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only administrators can delete documents.")
    doc = _find_doc(db, document_id)
    file_path = settings.UPLOAD_DIR / doc.stored_filename
    if file_path.exists():
        file_path.unlink(missing_ok=True)
    doc_id = doc.document_id
    db.delete(doc)
    log_audit(db, current_user, "DELETE_DOCUMENT", "document", doc_id, f"Deleted document {doc_id}")
    db.commit()
    return {"message": f"Document {doc_id} deleted."}
