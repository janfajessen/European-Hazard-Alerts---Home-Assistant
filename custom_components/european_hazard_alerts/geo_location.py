"""Geo-location entities for EAWS avalanche bulletin regions."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.geo_location import GeolocationEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, GEO_LOCATION_SOURCE
from .coordinator import EuropeanHazardCoordinator

_LOGGER = logging.getLogger(__name__)

_DANGER_ICONS: dict[int, str] = {
    1: "mdi:numeric-1-circle-outline",
    2: "mdi:numeric-2-circle",
    3: "mdi:numeric-3-circle",
    4: "mdi:numeric-4-circle",
    5: "mdi:numeric-5-circle",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up geo_location entities for EAWS bulletins."""
    coordinator: EuropeanHazardCoordinator = entry.runtime_data

    # Tracks active entities by key  →  EAWSGeolocationEvent
    tracked: dict[str, EAWSGeolocationEvent] = {}

    @callback
    def _handle_update() -> None:
        """Create new entities and update/retire existing ones."""
        if not coordinator.data:
            return

        bulletins = coordinator.data.get("eaws", {}).get("nearby_bulletins", [])
        # Only show regions with moderate danger or higher
        active: dict[str, dict] = {
            f"{entry.entry_id}_{b['region_id']}": b
            for b in bulletins
            if b.get("danger_level", 0) >= 2
        }

        new_entities: list[EAWSGeolocationEvent] = []

        for key, bulletin in active.items():
            if key in tracked:
                tracked[key].update_bulletin(bulletin)
            else:
                entity = EAWSGeolocationEvent(entry, bulletin)
                tracked[key] = entity
                new_entities.append(entity)

        if new_entities:
            async_add_entities(new_entities)

        # Mark expired regions unavailable
        for key in list(tracked):
            if key not in active:
                tracked[key].mark_unavailable()
                tracked.pop(key)

    # Subscribe to coordinator updates
    entry.async_on_unload(coordinator.async_add_listener(_handle_update))

    # Run once immediately if data is already available
    if coordinator.data:
        _handle_update()


class EAWSGeolocationEvent(GeolocationEvent):
    """
    A geo-location entity representing one EAWS micro-region
    with its avalanche danger level, pinned on the HA map.
    """

    _attr_should_poll = False
    _attr_source = GEO_LOCATION_SOURCE

    def __init__(self, entry: ConfigEntry, bulletin: dict) -> None:
        """Initialise with bulletin data."""
        super().__init__()
        self._entry = entry
        self._bulletin = bulletin
        self._available = True

        rid = bulletin.get("region_id", "unknown")
        self._attr_unique_id = f"{entry.entry_id}_eaws_{rid}"
        self._attr_name = bulletin.get("region_name", rid)

    # ── Entity state control ──────────────────────────────────────────────────

    @callback
    def update_bulletin(self, bulletin: dict) -> None:
        """Refresh data from coordinator update."""
        self._bulletin = bulletin
        self._available = True
        self.async_write_ha_state()

    @callback
    def mark_unavailable(self) -> None:
        """Mark as unavailable when the region leaves the radius / drops to level 1."""
        self._available = False
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        return self._available

    # ── GeolocationEvent required properties ─────────────────────────────────

    @property
    def source(self) -> str:
        return GEO_LOCATION_SOURCE

    @property
    def distance(self) -> float | None:
        """Distance in km from the configured monitoring point."""
        return self._bulletin.get("distance_km")

    @property
    def latitude(self) -> float | None:
        return self._bulletin.get("latitude")

    @property
    def longitude(self) -> float | None:
        return self._bulletin.get("longitude")

    # ── Icon reflects danger level ────────────────────────────────────────────

    @property
    def icon(self) -> str:
        level = self._bulletin.get("danger_level", 1)
        return _DANGER_ICONS.get(level, "mdi:image-filter-hdr")

    # ── Extra attributes ──────────────────────────────────────────────────────

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        b = self._bulletin
        return {
            "region_id":         b.get("region_id"),
            "danger_level":      b.get("danger_level"),
            "danger_level_text": b.get("danger_level_text"),
            "problem_types":     b.get("problem_types"),
            "aspects":           b.get("aspects"),
            "elevation_lower_m": b.get("elevation_lower"),
            "elevation_upper_m": b.get("elevation_upper"),
            "highlights":        b.get("highlights"),
            "valid_from":        b.get("valid_from"),
            "valid_until":       b.get("valid_until"),
            "distance_km":       b.get("distance_km"),
            "integration":       DOMAIN,
        }
