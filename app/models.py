import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Org(Base):
    __tablename__ = "orgs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    users: Mapped[list["User"]] = relationship(back_populates="org")
    sessions: Mapped[list["InterviewSession"]] = relationship(back_populates="org")


class User(Base):
    """An interviewer. No self-serve signup in slice 1 — seeded via app.seed."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    org_id: Mapped[str] = mapped_column(ForeignKey("orgs.id"))
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    org: Mapped["Org"] = relationship(back_populates="users")


class InterviewSession(Base):
    """A session code issued to a candidate. `role_json` stores the Role
    struct (id, title, seniority, competencies, context) verbatim so it can
    be re-embedded into the SessionToken byte-for-byte on issuance and used
    to label the report once it comes back."""

    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    org_id: Mapped[str] = mapped_column(ForeignKey("orgs.id"))
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    role_json: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    org: Mapped["Org"] = relationship(back_populates="sessions")
    report: Mapped["ReportUpload | None"] = relationship(back_populates="session", uselist=False)


class ReportUpload(Base):
    """A verified, signed screening report. `canonical_report_json` is the
    exact UTF-8 bytes the Mac app fed into Ed25519 signing (see
    ReportSigner.canonicalJSONString(for:)) — verification runs against
    those literal bytes, never a server-side re-derivation, so the check
    can't be defeated by float-formatting or key-order differences between
    Swift's JSONEncoder and Python's json module."""

    __tablename__ = "report_uploads"
    __table_args__ = (UniqueConstraint("session_id", name="uq_report_session"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"))
    org_id: Mapped[str] = mapped_column(ForeignKey("orgs.id"))

    device_public_key_b64: Mapped[str] = mapped_column(String(100))
    signature_b64: Mapped[str] = mapped_column(String(200))
    canonical_report_json: Mapped[str] = mapped_column(String)
    signed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    # Denormalised summary fields, parsed from canonical_report_json, purely
    # for cheap listing/filtering — never used for verification.
    role_title: Mapped[str] = mapped_column(String(200))
    recommendation: Mapped[str] = mapped_column(String(20))
    knowledge_score: Mapped[float] = mapped_column(Float)
    integrity_score: Mapped[float] = mapped_column(Float)
    summary: Mapped[str] = mapped_column(String)

    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    session: Mapped["InterviewSession"] = relationship(back_populates="report")
