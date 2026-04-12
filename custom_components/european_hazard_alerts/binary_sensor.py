"""Binary sensors for European Hazard Alerts."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import AWARENESS_TYPES, DOMAIN
from .coordinator import EuropeanHazardCoordinator


# ── Extended description dataclass ────────────────────────────────────────────

@dataclass(frozen=True, kw_only=True)
class EHABinarySensorDescription(BinarySensorEntityDescription):
    """Extends the standard description with our custom fields."""
    awareness_type: int | None = None
    source: str = "meteoalarm"


# ── Icon helper — MUST be defined before the description lists ────────────────

def _icon_for_type(slug: str) -> str:
    """Return a suitable MDI icon for each MeteoAlarm awareness type slug."""
    return {
        "wind":             "mdi:weather-windy",
        "snow_ice":         "mdi:snowflake",
        "thunderstorm":     "mdi:weather-lightning",
        "fog":              "mdi:weather-fog",
        "high_temperature": "mdi:thermometer-high",
        "low_temperature":  "mdi:thermometer-low",
        "coastal_event":    "mdi:waves",
        "forest_fire":      "mdi:fire",
        "avalanche":        "mdi:image-filter-hdr",
        "rain":             "mdi:weather-rainy",
        "flooding":         "mdi:home-flood",
        "rain_flood":       "mdi:weather-pouring",
    }.get(slug, "mdi:alert-circle")


# ── Entity descriptions ───────────────────────────────────────────────────────

_MA_DESCRIPTIONS: list[EHABinarySensorDescription] = [
    EHABinarySensorDescription(
        key="warning_active",
        translation_key="warning_active",
        device_class=BinarySensorDeviceClass.SAFETY,
        icon="mdi:alert",
        awareness_type=None,
        source="meteoalarm",
    ),
] + [
    EHABinarySensorDescription(
        key=f"warning_{type_name}",
        translation_key=f"warning_{type_name}",
        device_class=BinarySensorDeviceClass.SAFETY,
        icon=_icon_for_type(type_name),
        awareness_type=awt,
        source="meteoalarm",
    )
    for awt, type_name in AWARENESS_TYPES.items()
]

_EAWS_DESCRIPTIONS: list[EHABinarySensorDescription] = [
    EHABinarySensorDescription(
        key="avalanche_considerable",
        translation_key="avalanche_considerable",
        device_class=BinarySensorDeviceClass.SAFETY,
        icon="mdi:image-filter-hdr",
        awareness_type=None,
        source="eaws",
    ),
]


# ── Shared device info ────────────────────────────────────────────────────────

def _device_info(entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        manufacturer="EUMETNET / EAWS",
        model="European Hazard Alerts",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://meteoalarm.org",
    )


# ── Platform setup ────────────────────────────────────────────────────────────

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up binary sensors for this config entry."""
    coordinator: EuropeanHazardCoordinator = entry.runtime_data

    entities: list[BinarySensorEntity] = []
    for desc in _MA_DESCRIPTIONS:
        entities.append(MeteoAlarmBinarySensor(coordinator, entry, desc))
    for desc in _EAWS_DESCRIPTIONS:
        entities.append(EAWSBinarySensor(coordinator, entry, desc))

    async_add_entities(entities)


# ── MeteoAlarm binary sensor ──────────────────────────────────────────────────

class MeteoAlarmBinarySensor(
    CoordinatorEntity[EuropeanHazardCoordinator], BinarySensorEntity
):
    """Binary sensor tracking one MeteoAlarm awareness type (or master 'any warning')."""

    _attr_has_entity_name = True
    entity_description: EHABinarySensorDescription

    def __init__(
        self,
        coordinator: EuropeanHazardCoordinator,
        entry: ConfigEntry,
        description: EHABinarySensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = _device_info(entry)

    @property
    def is_on(self) -> bool | None:
        if not self.coordinator.data:
            return None
        ma = self.coordinator.data.get("meteoalarm", {})
        awt = self.entity_description.awareness_type

        if awt is None:
            return ma.get("has_warnings", False)
        return bool(ma.get("by_type", {}).get(awt))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if not self.coordinator.data:
            return {}
        ma = self.coordinator.data.get("meteoalarm", {})
        awt = self.entity_description.awareness_type

        if awt is None:
            return {
                "active_warning_count": ma.get("active_count", 0),
                "max_severity":         ma.get("max_level_name", "green"),
            }

        warnings = ma.get("by_type", {}).get(awt, [])
        if not warnings:
            return {}
        first = warnings[0]
        return {
            "severity":        first.get("awareness_level_name"),
            "severity_number": first.get("awareness_level"),
            "region":          first.get("region"),
            "description":     first.get("description"),
            "from":            first.get("from"),
            "until":           first.get("until"),
            "active_regions":  len(warnings),
        }


# ── EAWS binary sensor ────────────────────────────────────────────────────────

class EAWSBinarySensor(
    CoordinatorEntity[EuropeanHazardCoordinator], BinarySensorEntity
):
    """Binary sensor ON when the nearest EAWS region has danger level ≥ 3."""

    _attr_has_entity_name = True
    entity_description: EHABinarySensorDescription

    def __init__(
        self,
        coordinator: EuropeanHazardCoordinator,
        entry: ConfigEntry,
        description: EHABinarySensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = _device_info(entry)

    @property
    def is_on(self) -> bool | None:
        if not self.coordinator.data:
            return None
        nearest = self.coordinator.data.get("eaws", {}).get("nearest")
        if nearest is None:
            return None
        return nearest.get("danger_level", 0) >= 3

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if not self.coordinator.data:
            return {}
        nearest = self.coordinator.data.get("eaws", {}).get("nearest")
        if not nearest:
            return {}
        return {
            "danger_level":      nearest.get("danger_level"),
            "danger_level_text": nearest.get("danger_level_text"),
            "region":            nearest.get("region_name"),
            "distance_km":       nearest.get("distance_km"),
            "problem_types":     nearest.get("problem_types"),
            "aspects":           nearest.get("aspects"),
            "valid_until":       nearest.get("valid_until"),
        }
