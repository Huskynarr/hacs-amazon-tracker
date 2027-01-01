"""Persistent storage for Amazon package data."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import (
    STATUS_PRIORITY,
    STORAGE_KEY,
    STORAGE_VERSION,
)

_LOGGER = logging.getLogger(__name__)


def _parse_timestamp(value: Any, fallback: datetime) -> datetime:
    """Parse an ISO timestamp into an aware UTC datetime.

    Mail dates come with a timezone, timestamps written by the parser's fallback
    (``datetime.now().isoformat()``) do not; mixing them raised
    ``TypeError: can't subtract offset-naive and offset-aware datetimes`` on every
    setup once a real mail had been stored. Naive values are taken as local time.
    """
    try:
        parsed = datetime.fromisoformat(value)
    except (ValueError, TypeError):
        return fallback
    if parsed.tzinfo is None:
        parsed = parsed.astimezone()
    return parsed.astimezone(UTC)


class PackageStore:
    """Persistent storage for package data using HA Store."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Initialize the package store."""
        self._store = Store(
            hass,
            STORAGE_VERSION,
            f"{STORAGE_KEY}_{entry_id}",
        )
        self._packages: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        """Load packages from persistent storage."""
        data = await self._store.async_load()
        if data and isinstance(data, dict):
            self._packages = data.get("packages", {})
        _LOGGER.debug("Loaded %d packages from storage", len(self._packages))

    async def async_save(self) -> None:
        """Save packages to persistent storage."""
        await self._store.async_save({"packages": self._packages})

    @property
    def packages(self) -> dict[str, dict[str, Any]]:
        """Return all stored packages."""
        return self._packages

    def merge_packages(self, new_packages: list[dict[str, Any]]) -> list[str]:
        """Merge new package data into the store.

        Deduplicates by order number.
        Status only moves forward (ordered→shipped→delivered, never backwards).

        Returns list of order numbers that were added or updated.
        """
        changed: list[str] = []

        for pkg in new_packages:
            order_number = pkg.get("order_number")
            if not order_number:
                continue

            existing = self._packages.get(order_number)
            if existing is None:
                # New package
                self._packages[order_number] = pkg
                changed.append(order_number)
                _LOGGER.debug("New package: %s", order_number)
            else:
                # Update existing - merge fields, status only forward
                updated = False

                new_status = pkg.get("status")
                old_status = existing.get("status")
                if new_status and old_status:
                    new_priority = STATUS_PRIORITY.get(new_status, 0)
                    old_priority = STATUS_PRIORITY.get(old_status, 0)
                    if new_priority > old_priority:
                        existing["status"] = new_status
                        updated = True

                # A mail is "newer" only by its own Date. Rescans re-read old mails after newer
                # ones, so arrival order says nothing.
                epoch = datetime.min.replace(tzinfo=UTC)
                newer = bool(pkg.get("last_updated")) and (
                    not existing.get("last_updated")
                    or _parse_timestamp(pkg["last_updated"], epoch) > _parse_timestamp(existing["last_updated"], epoch)
                )

                # Fill fields only if current value is missing (never overwrite existing)
                for field in [
                    "carrier",
                    "tracking_number",
                    "product_name",
                ]:
                    new_val = pkg.get(field)
                    if new_val and not existing.get(field):
                        existing[field] = new_val
                        updated = True

                # The estimated delivery follows the newest mail that states one: Amazon moves
                # it in later mails ("Now arriving Friday"). An older mail only fills a gap.
                new_eta = pkg.get("estimated_delivery")
                old_eta = existing.get("estimated_delivery")
                if new_eta and (not old_eta or (newer and new_eta != old_eta)):
                    existing["estimated_delivery"] = new_eta
                    updated = True

                # last_updated only moves forward; it is the reference for "newer" and for age
                if newer:
                    existing["last_updated"] = pkg["last_updated"]
                    updated = True

                if updated:
                    changed.append(order_number)
                    _LOGGER.debug("Updated package: %s", order_number)

        return changed

    def get_active_packages(
        self,
        tracking_duration: int = 14,
        show_delivered: bool = True,
        delivered_duration: int = 3,
    ) -> dict[str, dict[str, Any]]:
        """Get filtered list of active packages.

        Args:
            tracking_duration: Max age in days to track packages.
            show_delivered: Whether to include delivered packages.
            delivered_duration: How long to show delivered packages (days).
        """
        now = datetime.now(UTC)
        result: dict[str, dict[str, Any]] = {}

        for order_number, pkg in self._packages.items():
            age = now - _parse_timestamp(pkg.get("last_updated", ""), now)

            # Skip packages older than tracking duration
            if age > timedelta(days=tracking_duration):
                continue

            # Handle delivered packages
            if pkg.get("status") == "delivered":
                if not show_delivered:
                    continue
                if age > timedelta(days=delivered_duration):
                    continue

            result[order_number] = pkg

        return result

    def cleanup_old_packages(self, max_age_days: int = 30) -> int:
        """Remove packages older than max_age_days.

        Returns number of removed packages.
        """
        now = datetime.now(UTC)
        to_remove: list[str] = []

        for order_number, pkg in self._packages.items():
            if now - _parse_timestamp(pkg.get("last_updated", ""), now) > timedelta(days=max_age_days):
                to_remove.append(order_number)

        for order_number in to_remove:
            del self._packages[order_number]

        if to_remove:
            _LOGGER.debug("Cleaned up %d old packages", len(to_remove))

        return len(to_remove)
