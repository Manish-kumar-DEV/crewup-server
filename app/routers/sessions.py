import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import get_settings
from app.db import get_db
from app.models import InterviewSession, User
from app.schemas import SessionCreateRequest, SessionCreateResponse, SessionListItem
from app.session_token import encode_session_token

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionCreateResponse)
def create_session(
    body: SessionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SessionCreateResponse:
    role_id = str(uuid.uuid4())
    role_json = {
        "id": role_id,
        "title": body.title,
        "seniority": body.seniority,
        "competencies": body.competencies,
        "context": body.context,
    }
    session = InterviewSession(org_id=current_user.org_id, created_by=current_user.id, role_json=role_json)
    db.add(session)
    db.commit()
    db.refresh(session)

    settings = get_settings()
    code = encode_session_token(
        session_id=session.id,
        role_id=role_id,
        title=body.title,
        seniority=body.seniority,
        competencies=body.competencies,
        context=body.context,
        created_at=session.created_at or datetime.now(timezone.utc),
        report_endpoint=f"{settings.public_base_url}/reports",
        org_id=current_user.org_id,
    )
    return SessionCreateResponse(sessionID=session.id, sessionCode=code)


@router.get("", response_model=list[SessionListItem])
def list_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SessionListItem]:
    sessions = (
        db.query(InterviewSession)
        .filter(InterviewSession.org_id == current_user.org_id)
        .order_by(InterviewSession.created_at.desc())
        .all()
    )
    return [
        SessionListItem(
            sessionID=s.id,
            title=s.role_json["title"],
            seniority=s.role_json["seniority"],
            createdAt=s.created_at.isoformat(),
            hasReport=s.report is not None,
        )
        for s in sessions
    ]
