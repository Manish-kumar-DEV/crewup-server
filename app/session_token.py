"""Builds a SessionToken-compatible code — the exact wire format
`Sources/CrewUpCore/Support/SessionToken.swift` decodes: base64url (no
padding) of `{sessionID, role, createdAt, reportEndpoint?, orgID?}` JSON,
dates as UTC "yyyy-MM-ddTHH:mm:ssZ" (no fractional seconds — Swift's default
`.iso8601` `JSONDecoder` strategy), UUIDs as their string form (case-
insensitive on decode, so Python's lowercase `str(uuid4())` is fine).

Verified empirically against the real Swift `SessionToken.decode(_:)` before
this module was written (see CrewUpCoreTests.SessionTokenInteropTests) —
this is not a guess at the format, it's pinned by that test.
"""

import base64
import json
from datetime import datetime, timezone


def _iso8601(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def encode_session_token(
    *,
    session_id: str,
    role_id: str,
    title: str,
    seniority: str,
    competencies: list[str],
    context: str,
    created_at: datetime,
    report_endpoint: str | None = None,
    org_id: str | None = None,
) -> str:
    token: dict = {
        "sessionID": session_id,
        "role": {
            "id": role_id,
            "title": title,
            "seniority": seniority,
            "competencies": competencies,
            "context": context,
        },
        "createdAt": _iso8601(created_at),
    }
    if report_endpoint is not None:
        token["reportEndpoint"] = report_endpoint
    if org_id is not None:
        token["orgID"] = org_id

    raw = json.dumps(token, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
