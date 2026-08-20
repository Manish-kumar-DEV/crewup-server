# crewup-server

Platform backend for Crew Up — slice 1. Issues interview session codes in the
exact wire format the Mac app already decodes (`SessionToken.swift`), accepts
signed screening reports back, and serves the anti-cheat overlay blocklist.

See [`ai-selector`](https://github.com/Manish-kumar-DEV/crew-up)'s
`DECISIONS.md` for why this exists and what it deliberately does *not* do yet
(no self-serve org signup, no live proctor, no job board).

## Stack

FastAPI + SQLAlchemy + Pydantic, managed with [uv](https://docs.astral.sh/uv/).
SQLite by default (`crewup.db`, zero setup); point `DATABASE_URL` at Postgres
for anything beyond a single developer's machine — the schema uses no
SQLite-only types. Migrations: `alembic` is a dependency but slice 1 uses
`Base.metadata.create_all()` for simplicity; add real migrations before this
touches production data.

## Setup

```bash
uv sync
```

Create the first org + interviewer (no self-serve signup in slice 1):

```bash
uv run python -m app.seed --org-name "Acme Inc" \
    --admin-email admin@acme.example --admin-password supersecret123
```

Run the server:

```bash
uv run uvicorn app.main:app --reload
```

`PUBLIC_BASE_URL` (default `http://127.0.0.1:8000`) is embedded in every
issued session token as `reportEndpoint` — set it to wherever the Mac app can
actually reach this server:

```bash
PUBLIC_BASE_URL=http://127.0.0.1:8199 uv run uvicorn app.main:app --port 8199
```

## API

- `POST /auth/login` — `{email, password}` → `{accessToken, tokenType}` (JWT, bearer)
- `POST /sessions` — auth required. `{title, seniority, competencies, context}`
  → `{sessionID, sessionCode}`. `sessionCode` is a base64url `SessionToken`
  blob — paste it straight into the Mac app's "Session Code" field.
- `GET /sessions` — auth required, org-scoped.
- `POST /reports` — no auth (the session code is the bearer of upload
  permission). Body is `{canonicalReportJson, signature, publicKey, signedAt}`
  — the *exact* bytes `ReportSigner` signed on-device, verified as literal
  bytes, never re-derived server-side (see `app/crypto.py`'s docstring for
  why that matters for Swift/Python interop).
- `GET /reports`, `GET /reports/{id}` — auth required, org-scoped.
- `GET /blocklist` — public. Overlay-tool bundle IDs / process names; the Mac
  app merges this into its hard-coded offline list when a session carries a
  `reportEndpoint` (wiring for the live fetch itself is not yet done — see
  Known gaps).

## Testing

```bash
uv run pytest -q
```

19 tests: auth, session issuance (byte-for-byte token-format checks), report
upload/verify (real Ed25519 signatures generated with the `cryptography`
library, including a tampered-body and a wrong-key case), tenant isolation.

A separate, real end-to-end round trip — the actual Swift `SessionToken`,
`ReportSigner`, and `ReportUploader` against a live instance of this server —
lives in `../ai-selector/Tests/CrewUpCoreTests/PlatformIntegrationTests.swift`.
It self-skips when no server is reachable; see that file's header to run it
for real. It caught a real bug during development (below) that the two test
suites, run separately, could not have caught.

## Known gaps / caught-during-development notes

- **UUID casing.** Swift's `UUID.uuidString` always encodes uppercase;
  session ids are stored lowercase (`str(uuid.uuid4())`). Every real upload
  from the Mac app has an uppercase `sessionID` in its signed body — the
  session lookup in `app/routers/reports.py` normalizes with `.lower()`.
  Found live, via `PlatformIntegrationTests`, not by either hermetic suite
  alone — regression test: `test_uppercase_session_id_still_resolves`.
- **Blocklist fetch isn't wired into a live interview session.** The
  endpoint exists and `OverlayProcessDetector` accepts an injected extra
  blocklist, but nothing on the Mac app side fetches it yet —
  `IntegrityMonitor`'s detector list is built once at `InterviewViewModel`
  construction, before any session/network state is known. Wiring this needs
  a small `IntegrityMonitor` API to swap a detector's config after `start()`,
  deliberately deferred rather than rushed into a class ~50 other tests and
  the whole app depend on.
- **No re-upload / retry path.** A second upload attempt for a session that
  already has a report is rejected (409) rather than replacing it. Fine for
  slice 1 (one interview, one report); revisit if partial-upload failure
  recovery becomes a real need.
- **`StarletteDeprecationWarning`** about `httpx`/`starlette.testclient` in
  the test output — harmless, from FastAPI's `TestClient`, not this code.
