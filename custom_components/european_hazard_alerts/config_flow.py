"""Config flow for European Hazard Alerts."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_NAME
from homeassistant.helpers import selector

from .const import (
    CONF_RADIUS,
    CONF_SCAN_INTERVAL,
    CONF_TRACK_HOME,
    DEFAULT_RADIUS,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MIN_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


class EuropeanHazardConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow for European Hazard Alerts."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the setup form and create the entry on submit."""
        errors: dict[str, str] = {}

        if user_input is not None:
            track_home: bool = bool(user_input.get(CONF_TRACK_HOME, False))
            location: dict = user_input.get("location", {})
            if track_home:
                lat: float = self.hass.config.latitude
                lon: float = self.hass.config.longitude
            else:
                lat = location.get("latitude", self.hass.config.latitude)
                lon = location.get("longitude", self.hass.config.longitude)
            # LocationSelector returns radius in metres when radius=True
            radius_m: float = location.get("radius", DEFAULT_RADIUS * 1000)
            radius_km: float = round(radius_m / 1000, 1)

            default_name = (
                "European Hazard Alerts (Home)"
                if track_home
                else f"European Hazard Alerts {lat:.2f},{lon:.2f}"
            )
            name: str = user_input.get(CONF_NAME, default_name)
            scan_interval: int = int(
                user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            )

            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                errors["location"] = "invalid_coordinates"
            elif scan_interval < MIN_SCAN_INTERVAL:
                errors[CONF_SCAN_INTERVAL] = "scan_interval_too_short"
            else:
                # Unique ID prevents duplicates: one "home"-tracking entry,
                # or one entry per exact static location
                unique_id = "home" if track_home else f"{lat:.4f}_{lon:.4f}"
                await self.async_set_unique_id(unique_id)
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=name,
                    data={
                        CONF_NAME:          name,
                        CONF_LATITUDE:      lat,
                        CONF_LONGITUDE:     lon,
                        CONF_RADIUS:        radius_km,
                        CONF_SCAN_INTERVAL: scan_interval,
                        CONF_TRACK_HOME:    track_home,
                    },
                )

        default_location: dict = {
            "latitude":  self.hass.config.latitude,
            "longitude": self.hass.config.longitude,
            "radius":    DEFAULT_RADIUS * 1000,  # metres
        }

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default="European Hazard Alerts"): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
                ),
                vol.Required(
                    CONF_TRACK_HOME, default=False
                ): selector.BooleanSelector(),
                vol.Required("location", default=default_location): selector.LocationSelector(
                    selector.LocationSelectorConfig(radius=True)
                ),
                vol.Optional(
                    CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL,
                        max=60,
                        step=5,
                        unit_of_measurement="min",
                        mode=selector.NumberSelectorMode.SLIDER,
                    )
                ),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )
