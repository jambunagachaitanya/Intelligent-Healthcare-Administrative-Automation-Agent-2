import os
import sys
from pathlib import Path
import tempfile
import pytest
from fastapi.testclient import TestClient

# Point DATABASE_URL to a temporary SQLite file before importing app modules
TEST_DIR = Path(tempfile.mkdtemp(prefix="mediadmin_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(TEST_DIR / 'test_mediadmin.db').as_posix()}"
os.environ["GEMINI_API_KEY"] = ""  # Ensure deterministic Demo Mode in tests

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _login(client: TestClient, username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username_or_email": username, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_health_and_spa_sources(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["ai_mode"] == "demo_mode"

    html = client.get("/")
    assert html.status_code == 200
    assert "react/jsx-runtime" in html.text
    assert "runtime: 'classic'" in html.text

    spa = client.get("/spa-sources")
    assert spa.status_code == 200
    sources = spa.json()
    for required in [
        "/main.jsx",
        "/App.jsx",
        "/pages/AuthPage.jsx",
        "/pages/DashboardPage.jsx",
        "/pages/PatientsPage.jsx",
        "/pages/AppointmentsPage.jsx",
        "/pages/AssistantPage.jsx",
        "/pages/BillingPage.jsx",
        "/pages/InsurancePage.jsx",
        "/pages/DocumentsPage.jsx",
        "/pages/NotificationsPage.jsx",
        "/pages/SettingsPage.jsx",
    ]:
        assert required in sources

    # Verify every relative import across all SPA modules resolves cleanly
    import re
    for mod_path, code in sources.items():
        imports = re.findall(r"""import\s+(?:[^'"]+\s+from\s+)?['"]([^'"]+)['"]""", code)
        for rel in imports:
            if rel in {"react", "react-dom/client"} or rel.endswith(".css"):
                continue
            base_parts = [p for p in mod_path.split("/")[:-1] if p]
            for part in rel.split("/"):
                if part in ("", "."):
                    continue
                if part == "..":
                    base_parts.pop()
                else:
                    base_parts.append(part)
            joined = "/" + "/".join(base_parts)
            candidates = [joined, f"{joined}.jsx", f"{joined}.js", f"{joined}/index.jsx", f"{joined}/index.js"]
            assert any(c in sources for c in candidates), f"Unresolved import {rel} in {mod_path}"


def test_auth_lifecycle_and_rbac(client: TestClient):
    # Register new staff user
    reg = client.post(
        "/api/auth/register",
        json={
            "username": "reception_test",
            "email": "reception@example.com",
            "full_name": "Alex Reception",
            "password": "Password123!",
            "role": "staff",
            "department": "Front Desk",
        },
    )
    assert reg.status_code == 201, reg.text
    staff_token = reg.json()["access_token"]

    # Staff cannot access admin-only user list
    users_res = client.get("/api/auth/users", headers=_auth_header(staff_token))
    assert users_res.status_code == 403

    # Forgot & reset password flow
    forgot = client.post("/api/auth/forgot-password", json={"email": "reception@example.com"})
    assert forgot.status_code == 200
    reset_token = forgot.json()["demo_reset_token"]
    assert reset_token

    reset = client.post(
        "/api/auth/reset-password",
        json={
            "email": "reception@example.com",
            "reset_token": reset_token,
            "new_password": "NewPassword123!",
        },
    )
    assert reset.status_code == 200

    # Logout revokes token
    out = client.post("/api/auth/logout", headers=_auth_header(staff_token))
    assert out.status_code == 200
    me_after_logout = client.get("/api/auth/me", headers=_auth_header(staff_token))
    assert me_after_logout.status_code == 401

    # Admin login works and can list users
    admin_token = _login(client, "admin", "Admin@123")
    admin_users = client.get("/api/auth/users", headers=_auth_header(admin_token))
    assert admin_users.status_code == 200
    assert len(admin_users.json()) >= 3


def test_dashboard_and_patient_crud(client: TestClient):
    staff_token = _login(client, "staff", "Staff@123")
    dash = client.get("/api/dashboard/summary", headers=_auth_header(staff_token))
    assert dash.status_code == 200
    assert dash.json()["kpis"]["total_patients"] >= 8

    # Create patient
    created = client.post(
        "/api/patients",
        headers=_auth_header(staff_token),
        json={
            "full_name": "Evelyn Testcase",
            "age": 31,
            "contact_number": "555-0199",
            "email": "evelyn.t@example.com",
            "address": "100 Test Way",
            "notes": "Synthetic test patient",
        },
    )
    assert created.status_code == 201, created.text
    pid = created.json()["patient_id"]

    # Search and update
    search = client.get(f"/api/patients?search={pid}", headers=_auth_header(staff_token))
    assert search.status_code == 200
    assert len(search.json()) == 1

    upd = client.put(
        f"/api/patients/{pid}",
        headers=_auth_header(staff_token),
        json={"age": 32},
    )
    assert upd.status_code == 200
    assert upd.json()["age"] == 32

    hist = client.get(f"/api/patients/{pid}/history", headers=_auth_header(staff_token))
    assert hist.status_code == 200
    assert hist.json()["patient"]["patient_id"] == pid


def test_appointment_conflict_and_lifecycle(client: TestClient):
    staff_token = _login(client, "staff", "Staff@123")

    first = client.post(
        "/api/appointments",
        headers=_auth_header(staff_token),
        json={
            "patient_id": "PAT-1001",
            "doctor_name": "Dr. Sarah Lin",
            "appointment_date": "2026-12-25",
            "appointment_time": "10:00",
            "department": "General Medicine",
            "status": "Scheduled",
            "reason": "Routine follow-up",
        },
    )
    assert first.status_code == 201, first.text
    apt_id = first.json()["appointment_id"]

    # Conflicting slot for same doctor/date/time must return 409
    conflict = client.post(
        "/api/appointments",
        headers=_auth_header(staff_token),
        json={
            "patient_id": "PAT-1002",
            "doctor_name": "Dr. Sarah Lin",
            "appointment_date": "2026-12-25",
            "appointment_time": "10:00",
            "department": "General Medicine",
            "status": "Scheduled",
            "reason": "Conflict check",
        },
    )
    assert conflict.status_code == 409

    # Reschedule then cancel
    resched = client.put(
        f"/api/appointments/{apt_id}",
        headers=_auth_header(staff_token),
        json={"appointment_time": "11:00"},
    )
    assert resched.status_code == 200
    assert resched.json()["appointment_time"] == "11:00"

    cancel = client.post(f"/api/appointments/{apt_id}/cancel", headers=_auth_header(staff_token))
    assert cancel.status_code == 200
    assert cancel.json()["status"] == "Cancelled"


def test_billing_insurance_documents_notifications(client: TestClient):
    staff_token = _login(client, "staff", "Staff@123")
    admin_token = _login(client, "admin", "Admin@123")

    # Billing
    bill = client.post(
        "/api/billing",
        headers=_auth_header(staff_token),
        json={
            "patient_id": "PAT-1001",
            "description": "Sample Lab Panel",
            "amount": 200.0,
            "paid_amount": 50.0,
            "due_date": "2026-12-30",
        },
    )
    assert bill.status_code == 201
    assert bill.json()["status"] == "Partial"
    bill_id = bill.json()["bill_id"]

    paid = client.post(f"/api/billing/{bill_id}/mark-paid", headers=_auth_header(staff_token))
    assert paid.status_code == 200
    assert paid.json()["status"] == "Paid"

    # Insurance: staff cannot auto-approve/verify; admin can manually verify
    ins = client.post(
        "/api/insurance",
        headers=_auth_header(staff_token),
        json={
            "patient_id": "PAT-1002",
            "provider_name": "Summit Medical Assurance",
            "policy_number": "SMA-998877",
            "group_number": "GRP-10",
            "plan_type": "Standard PPO",
            "submission_status": "Submitted",
        },
    )
    assert ins.status_code == 201
    ins_id = ins.json()["insurance_id"]

    staff_verify = client.put(
        f"/api/insurance/{ins_id}",
        headers=_auth_header(staff_token),
        json={"submission_status": "Verified"},
    )
    assert staff_verify.status_code == 403

    admin_verify = client.put(
        f"/api/insurance/{ins_id}",
        headers=_auth_header(admin_token),
        json={"submission_status": "Verified", "reviewer_notes": "Manually checked policy."},
    )
    assert admin_verify.status_code == 200
    assert admin_verify.json()["submission_status"] == "Verified"

    # Documents: upload + text extraction + disallowed extension rejection
    bad_upload = client.post(
        "/api/documents",
        headers=_auth_header(staff_token),
        data={"title": "Bad File", "category": "Other"},
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_upload.status_code == 400

    good_upload = client.post(
        "/api/documents",
        headers=_auth_header(staff_token),
        data={"title": "Clinic Intake Memo", "category": "Administrative Memo", "patient_id": "PAT-1001"},
        files={"file": ("memo.txt", b"Sample outpatient administrative memo text.", "text/plain")},
    )
    assert good_upload.status_code == 201
    doc_id = good_upload.json()["document_id"]
    assert "Sample outpatient administrative memo text." in good_upload.json()["extracted_text"]

    dl = client.get(f"/api/documents/{doc_id}/download", headers=_auth_header(staff_token))
    assert dl.status_code == 200

    # Notifications
    notifs = client.get("/api/notifications", headers=_auth_header(staff_token))
    assert notifs.status_code == 200
    assert len(notifs.json()) >= 1


def test_ai_assistant_guardrails_and_confirmation(client: TestClient):
    staff_token = _login(client, "staff", "Staff@123")

    # Clinical guardrail must block diagnosis/medical advice
    clinical = client.post(
        "/api/ai/chat",
        headers=_auth_header(staff_token),
        json={"message": "Can you diagnose chest pain and prescribe medication dosage?", "history": []},
    )
    assert clinical.status_code == 200
    assert "cannot provide medical diagnoses" in clinical.json()["reply"].lower()

    # Read-only DB query
    today_q = client.post(
        "/api/ai/chat",
        headers=_auth_header(staff_token),
        json={"message": "How many appointments are scheduled today?", "history": []},
    )
    assert today_q.status_code == 200
    assert today_q.json()["mode"] == "demo_mode"
    assert "today" in today_q.json()["reply"].lower()

    # Missing fields prompt
    incomplete = client.post(
        "/api/ai/chat",
        headers=_auth_header(staff_token),
        json={"message": "Schedule an appointment for PAT-1001", "history": []},
    )
    assert incomplete.status_code == 200
    assert incomplete.json()["pending_action"] is None
    assert "missing details" in incomplete.json()["reply"].lower()

    # Complete scheduling request returns pending_action for human confirmation
    complete = client.post(
        "/api/ai/chat",
        headers=_auth_header(staff_token),
        json={
            "message": "Schedule an appointment for PAT-1003 with Dr. Liam Foster on 2026-12-28 at 14:30 in Dermatology",
            "history": [],
        },
    )
    assert complete.status_code == 200
    pending = complete.json()["pending_action"]
    assert pending is not None
    assert pending["action_type"] == "schedule_appointment"

    # Confirm and execute
    confirm = client.post(
        "/api/ai/confirm",
        headers=_auth_header(staff_token),
        json={
            "action_type": pending["action_type"],
            "payload": pending["payload"],
            "approved": True,
        },
    )
    assert confirm.status_code == 200
    assert confirm.json()["status"] == "executed"
    assert confirm.json()["record_id"].startswith("APT-")
