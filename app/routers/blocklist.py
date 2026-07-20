from fastapi import APIRouter

from app.schemas import BlocklistResponse

router = APIRouter(prefix="/blocklist", tags=["blocklist"])

# Mirrors OverlayProcessDetector.knownBundleIDs / knownProcessNames in
# Sources/CrewUpCore/AntiCheat/Detectors.swift — the server-updatable list
# that detector's doc comment anticipated. The Mac app's hard-coded list
# stays the offline floor; this is the union it merges in when a session
# carries a reportEndpoint. Update this list, not the Swift constants, to
# ship a new blocked tool without an app release.
BUNDLE_IDS = [
    "com.cluely.app",
    "com.interviewcoder.app",
]
PROCESS_NAMES = [
    "cluely",
    "interview coder",
    "interviewcoder",
    "leetcode whisperer",
]


@router.get("", response_model=BlocklistResponse)
def get_blocklist() -> BlocklistResponse:
    return BlocklistResponse(bundleIDs=BUNDLE_IDS, processNames=PROCESS_NAMES)
