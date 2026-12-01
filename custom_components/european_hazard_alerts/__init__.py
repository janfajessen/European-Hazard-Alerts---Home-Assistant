"""European Hazard Alerts — MeteoAlarm + EAWS for Home Assistant."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.start import async_at_start

from .const import DOMAIN
from .coordinator import EuropeanHazardCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.SENSOR,
    Platform.GEO_LOCATION,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up European Hazard Alerts from a config entry."""
    coordinator = EuropeanHazardCoordinator(hass, entry)

    # Store coordinator on the entry (HA 2024.3+ runtime_data pattern)
    entry.runtime_data = coordinator

    if coordinator.track_home:
        coordinator.async_track_home()
        entry.async_on_unload(coordinator.async_untrack_home)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def _async_first_refresh(_hass: HomeAssistant) -> None:
        # Deferred until HA has finished starting so slow external APIs
        # don't delay the overall startup ("Waiting for integrations...").
        # Plain refresh (not async_config_entry_first_refresh) since the
        # entry is no longer in SETUP_IN_PROGRESS state at this point.
        await coordinator.async_refresh()

    entry.async_on_unload(async_at_start(hass, _async_first_refresh))

    # Reload entry if options change
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload entry when its options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)
