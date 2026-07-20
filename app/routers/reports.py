import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.crypto import verify_signature
from app.db import get_db
from app.models import InterviewSession, ReportUpload, User
from app.schemas import ReportDetail, ReportListItem, ReportUploadRequest, ReportUploadResponse

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("", response_model=ReportUploadResponse, status_code=status.HTTP_201_CREATED)
def upload_report(body: ReportUploadRequest, db: Session = Depends(get_db)) -> ReportUploadResponse:
    # Verify over the literal bytes the client signed — never a re-derived
    # JSON encoding. See app/crypto.py's module docstring.
    if not verify_signature(body.publicKey, body.signature, body.canonicalReportJson.encode("utf-8")):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Signature does not verify")

    try:
        report = json.loads(body.canonicalReportJson)
    except json.JSONDecodeError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="canonicalReportJson is not valid JSON")

    session_id = report.get("sessionID")
    if not session_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Report has no sessionID — only platform-issued sessions can upload",
        )
    # Swift's `UUID.uuidString` always encodes uppercase; session ids are
    # stored lowercase (Python's `str(uuid.uuid4())`). Normalize before the
    # lookup — found live, against a real Swift-signed upload, before this
    # comment existed.
    session = db.get(InterviewSession, session_id.lower())
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown session")

    try:
        role = report.get("role", {})
        upload = ReportUpload(
            session_id=session.id,
            org_id=session.org_id,
            device_public_key_b64=body.publicKey,
            signature_b64=body.signature,
            canonical_report_json=body.canonicalReportJson,
            signed_at=_parse_iso8601(body.signedAt),
            role_title=role.get("title", ""),
            recommendation=report.get("recommendation", ""),
            knowledge_score=report.get("knowledgeScore", 0.0),
            integrity_score=report.get("integrityScore", 0.0),
            summary=report.get("summary", ""),
        )
        db.add(upload)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="A report was already uploaded for this session"
        )
    db.refresh(upload)
    return ReportUploadResponse(id=upload.id, verified=True)


@router.get("", response_model=list[ReportListItem])
def list_reports(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[ReportListItem]:
    uploads = (
        db.query(ReportUpload)
        .filter(ReportUpload.org_id == current_user.org_id)
        .order_by(ReportUpload.received_at.desc())
        .all()
    )
    return [_to_list_item(u) for u in uploads]


@router.get("/{report_id}", response_model=ReportDetail)
def get_report(
    report_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ReportDetail:
    upload = db.get(ReportUpload, report_id)
    if upload is None or upload.org_id != current_user.org_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    return ReportDetail(
        **_to_list_item(upload).model_dump(),
        summary=upload.summary,
        canonicalReportJson=upload.canonical_report_json,
    )


def _to_list_item(u: ReportUpload) -> ReportListItem:
    return ReportListItem(
        id=u.id,
        sessionID=u.session_id,
        roleTitle=u.role_title,
        recommendation=u.recommendation,
        knowledgeScore=u.knowledge_score,
        integrityScore=u.integrity_score,
        receivedAt=u.received_at.isoformat(),
    )


def _parse_iso8601(value: str):
    from datetime import datetime

    return datetime.fromisoformat(value.replace("Z", "+00:00"))
