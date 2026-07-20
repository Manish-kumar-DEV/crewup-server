from pydantic import BaseModel


class LoginRequest(BaseModel):
    # Plain str, not EmailStr: email-validator's deliverability check does a
    # live DNS lookup and rejects RFC 2606 reserved test domains — both wrong
    # for a login endpoint (no reason to hit the network to check a password).
    email: str
    password: str


class LoginResponse(BaseModel):
    accessToken: str
    tokenType: str = "bearer"


class SessionCreateRequest(BaseModel):
    title: str
    seniority: str = "mid-level"
    competencies: list[str]
    context: str = ""


class SessionCreateResponse(BaseModel):
    sessionID: str
    sessionCode: str


class SessionListItem(BaseModel):
    sessionID: str
    title: str
    seniority: str
    createdAt: str
    hasReport: bool


class ReportUploadRequest(BaseModel):
    """The exact bytes `ReportSigner` fed into Ed25519 signing, plus the
    signature over them. `canonicalReportJson` is verified byte-for-byte —
    never re-derived server-side. See app/crypto.py."""

    canonicalReportJson: str
    signature: str
    publicKey: str
    signedAt: str


class ReportUploadResponse(BaseModel):
    id: str
    verified: bool


class ReportListItem(BaseModel):
    id: str
    sessionID: str
    roleTitle: str
    recommendation: str
    knowledgeScore: float
    integrityScore: float
    receivedAt: str


class ReportDetail(ReportListItem):
    summary: str
    canonicalReportJson: str


class BlocklistResponse(BaseModel):
    bundleIDs: list[str]
    processNames: list[str]
