"""Sensors for European Hazard Alerts."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import AWARENESS_TYPES, DOMAIN
from .coordinator import EuropeanHazardCoordinator


@dataclass(frozen=True, kw_only=True)
class EHASensorDescription(SensorEntityDescription):
    """Extended sensor description."""
    # Which top-level data section this reads: "meteoalarm" | "eaws" | "meta"
    section: str = "meteoalarm"


SENSOR_DESCRIPTIONS: tuple[EHASensorDescription, ...] = (
    # ── MeteoAlarm summaries ────────────────────────────────────────────
    EHASensorDescription(
        key="max_severity",
        translation_key="max_severity",
        icon="mdi:alert-circle-outline",
        section="meteoalarm",
    ),
    EHASensorDescription(
        key="active_warning_count",
        translation_key="active_warning_count",
        icon="mdi:counter",
        state_class=SensorStateClass.MEASUREMENT,
        section="meteoalarm",
    ),
    EHASensorDescription(
        key="country",
        translation_key="country",
        icon="mdi:earth",
        section="meta",
    ),
    # ── EAWS / avalanche ────────────────────────────────────────────────
    EHASensorDescription(
        key="avalanche_danger_level",
        translation_key="avalanche_danger_level",
        icon="mdi:image-filter-hdr",
        state_class=SensorStateClass.MEASUREMENT,
        section="eaws",
    ),
    EHASensorDescription(
        key="avalanche_danger_text",
        translation_key="avalanche_danger_text",
        icon="mdi:image-filter-hdr",
        section="eaws",
    ),
    EHASensorDescription(
        key="avalanche_main_problem",
        translation_key="avalanche_main_problem",
        icon="mdi:snowflake-alert",
        section="eaws",
    ),
    EHASensorDescription(
        key="avalanche_nearest_region",
        translation_key="avalanche_nearest_region",
        icon="mdi:map-marker",
        section="eaws",
    ),
    EHASensorDescription(
        key="avalanche_nearest_distance",
        translation_key="avalanche_nearest_distance",
        icon="mdi:map-marker-distance",
        native_unit_of_measurement="km",
        state_class=SensorStateClass.MEASUREMENT,
        section="eaws",
    ),
)


def _device_info(entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        manufacturer="EUMETNET / EAWS",
        model="European Hazard Alerts",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://meteoalarm.org",
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors for this config entry."""
    coordinator: EuropeanHazardCoordinator = entry.runtime_data
    async_add_entities(
        EHASensor(coordinator, entry, desc) for desc in SENSOR_DESCRIPTIONS
    )


class EHASensor(CoordinatorEntity[EuropeanHazardCoordinator], SensorEntity):
    """Single sensor that reads a specific field from coordinator data."""

    _attr_has_entity_name = True
    entity_description: EHASensorDescription

    def __init__(
        self,
        coordinator: EuropeanHazardCoordinator,
        entry: ConfigEntry,
        description: EHASensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = _device_info(entry)

    # ── State ─────────────────────────────────────────────────────────────────

    @property
    def native_value(self) -> Any:  # noqa: ANN401
        if not self.coordinator.data:
            return None

        key = self.entity_description.key
        ma = self.coordinator.data.get("meteoalarm", {})
        eaws = self.coordinator.data.get("eaws", {})
        nearest = eaws.get("nearest")

        match key:
            case "max_severity":
                return ma.get("max_level_name", "green")
            case "active_warning_count":
                return ma.get("active_count", 0)
            case "country":
                return self.coordinator.data.get("country_code")
            case "avalanche_danger_level":
                return nearest.get("danger_level") if nearest else None
            case "avalanche_danger_text":
                return nearest.get("danger_level_text") if nearest else None
            case "avalanche_main_problem":
                if nearest and nearest.get("problem_types"):
                    return nearest["problem_types"][0]
                return None
            case "avalanche_nearest_region":
                return nearest.get("region_name") if nearest else None
            case "avalanche_nearest_distance":
                return nearest.get("distance_km") if nearest else None
        return None

    # ── Attributes ────────────────────────────────────────────────────────────

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if not self.coordinator.data:
            return {}

        key = self.entity_description.key
        ma = self.coordinator.data.get("meteoalarm", {})
        eaws = self.coordinator.data.get("eaws", {})
        nearest = eaws.get("nearest")

        match key:
            case "max_severity":
                active_types = [
                    AWARENESS_TYPES[awt]
                    for awt, warnings in ma.get("by_type", {}).items()
                    if warnings
                ]
                return {
                    "max_level_number": ma.get("max_level"),
                    "active_warning_types": active_types,
                }
            case "active_warning_count":
                return {
                    "warnings": [
                        {
                            "type":     w.get("awareness_type_name"),
                            "severity": w.get("awareness_level_name"),
                            "region":   w.get("region"),
                            "until":    w.get("until"),
                        }
                        for w in ma.get("warnings", [])
                    ]
                }
            case "avalanche_danger_level" if nearest:
                return {
                    "problem_types":    nearest.get("problem_types"),
                    "aspects":          nearest.get("aspects"),
                    "elevation_lower":  nearest.get("elevation_lower"),
                    "elevation_upper":  nearest.get("elevation_upper"),
                    "highlights":       nearest.get("highlights"),
                    "valid_from":       nearest.get("valid_from"),
                    "valid_until":      nearest.get("valid_until"),
                    "nearby_region_count": len(eaws.get("nearby_bulletins", [])),
                    "max_danger_in_radius": eaws.get("max_danger_level"),
                }
            case "avalanche_nearest_region" if nearest:
                return {
                    "region_id":        nearest.get("region_id"),
                    "latitude":         nearest.get("latitude"),
                    "longitude":        nearest.get("longitude"),
                }
        return {}
