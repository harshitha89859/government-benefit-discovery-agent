import logging
from dataclasses import dataclass

import httpx

from app.core.config import Settings, get_settings
from app.schemas.tracking import TrackingStatusEnum

logger = logging.getLogger(__name__)


class OfficialTrackingUnavailableError(RuntimeError):
    """Raised cleanly when no authorized official status integration is configured or reachable."""


@dataclass
class OfficialStatusPayload:
    status: str
    description: str | None = None


class OfficialStatusClient:
    """
    Documented API client for authorized official government status checks.

    Never scrapes HTML portals, bypasses CAPTCHAs/OTPs, or logs credentials.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def is_configured(self) -> bool:
        return bool(
            self.settings.OFFICIAL_STATUS_API_ENABLED
            and self.settings.OFFICIAL_STATUS_API_BASE_URL
            and self.settings.OFFICIAL_STATUS_API_BASE_URL.strip()
        )

    def fetch_status(self, *, tracking_reference: str) -> OfficialStatusPayload:
        if not self.is_configured():
            raise OfficialTrackingUnavailableError(
                "No authorized official portal status API is configured for this environment. "
                "Use Manual Portal Update or wait for an administrator-verified update."
            )

        if not tracking_reference or not tracking_reference.strip():
            raise OfficialTrackingUnavailableError(
                "A valid application reference number is required to query the official portal API."
            )

        base_url = self.settings.OFFICIAL_STATUS_API_BASE_URL.rstrip("/")
        url = f"{base_url}/status/{tracking_reference.strip()}"
        headers = {"Accept": "application/json"}
        if self.settings.OFFICIAL_STATUS_API_KEY and self.settings.OFFICIAL_STATUS_API_KEY.strip():
            headers["Authorization"] = f"Bearer {self.settings.OFFICIAL_STATUS_API_KEY.strip()}"

        try:
            with httpx.Client(timeout=self.settings.OFFICIAL_STATUS_API_TIMEOUT_SECONDS) as client:
                resp = client.get(url, headers=headers)
        except httpx.HTTPError as exc:
            logger.warning("Official tracking endpoint unreachable: %s", type(exc).__name__)
            raise OfficialTrackingUnavailableError(
                "Official status service is currently unreachable. Previously recorded status remains intact."
            ) from exc

        if resp.status_code >= 400:
            logger.warning("Official tracking endpoint returned HTTP %s", resp.status_code)
            raise OfficialTrackingUnavailableError(
                f"Official status service returned HTTP {resp.status_code}. Please try again later."
            )

        try:
            data = resp.json()
        except ValueError as exc:
            raise OfficialTrackingUnavailableError(
                "Official status service returned an invalid response payload."
            ) from exc

        raw_status = str(data.get("status", "")).strip().upper()
        valid_values = {s.value for s in TrackingStatusEnum}
        if raw_status not in valid_values:
            raise OfficialTrackingUnavailableError(
                "Official status service returned an unrecognized status value."
            )

        desc = data.get("description")
        clean_desc = " ".join(str(desc).strip().split())[:1000] if desc else None
        return OfficialStatusPayload(status=raw_status, description=clean_desc)
