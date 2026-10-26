"""Constants for European Hazard Alerts integration."""
from __future__ import annotations

DOMAIN = "european_hazard_alerts"

# Config keys
CONF_RADIUS = "radius"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_TRACK_HOME = "track_home"

# Defaults
DEFAULT_RADIUS = 200.0          # km
DEFAULT_SCAN_INTERVAL = 15      # minutes
MIN_SCAN_INTERVAL = 10          # minutes

# Platforms
PLATFORMS = ["binary_sensor", "sensor", "geo_location"]

# ── MeteoAlarm ──────────────────────────────────────────────────────────────
METEOALARM_FEED_URL = (
    "https://feeds.meteoalarm.org/feeds/meteoalarm-legacy-atom-{country}"
)

# awareness_type codes → slug (used as entity key suffix and translation key)
AWARENESS_TYPES: dict[int, str] = {
    1:  "wind",
    2:  "snow_ice",
    3:  "thunderstorm",
    4:  "fog",
    5:  "high_temperature",
    6:  "low_temperature",
    7:  "coastal_event",
    8:  "forest_fire",
    9:  "avalanche",
    10: "rain",
    11: "flooding",
    12: "rain_flood",
}

# awareness_level codes → name
AWARENESS_LEVELS: dict[int, str] = {
    1: "green",
    2: "yellow",
    3: "orange",
    4: "red",
}

# ISO 3166-1 alpha-2 → MeteoAlarm feed slug
COUNTRY_TO_FEED: dict[str, str] = {
    "AD": "andorra",
    "AT": "austria",
    "BE": "belgium",
    "BA": "bosnia-herzegovina",
    "BG": "bulgaria",
    "HR": "croatia",
    "CY": "cyprus",
    "CZ": "czechia",
    "DK": "denmark",
    "EE": "estonia",
    "FI": "finland",
    "FR": "france",
    "DE": "germany",
    "GR": "greece",
    "HU": "hungary",
    "IS": "iceland",
    "IE": "ireland",
    "IL": "israel",
    "IT": "italy",
    "LV": "latvia",
    "LT": "lithuania",
    "LU": "luxembourg",
    "MT": "malta",
    "MD": "moldova",
    "ME": "montenegro",
    "NL": "netherlands",
    "MK": "republic-of-north-macedonia",
    "NO": "norway",
    "PL": "poland",
    "PT": "portugal",
    "RO": "romania",
    "RS": "serbia",
    "SK": "slovakia",
    "SI": "slovenia",
    "ES": "spain",
    "SE": "sweden",
    "CH": "switzerland",
    "UA": "ukraine",
    "GB": "united-kingdom",
}

# ── Nominatim (reverse geocoding) ───────────────────────────────────────────
NOMINATIM_URL = (
    "https://nominatim.openstreetmap.org/reverse"
    "?lat={lat}&lon={lon}&format=json&zoom=10&addressdetails=1"
)
NOMINATIM_HEADERS = {
    "User-Agent": "HomeAssistant-EuropeanHazardAlerts/1.0 (github.com/janfajessen)"
}

# ── EAWS / avalanche.report ──────────────────────────────────────────────────
EAWS_BULLETINS_URL = "https://avalanche.report/api/v1/public/bulletins?lang=en"
EAWS_REGIONS_URL   = "https://avalanche.report/api/v1/public/regions"

# EAWS text → numeric danger level
EAWS_DANGER_LEVELS: dict[str, int] = {
    "low":       1,
    "moderate":  2,
    "considerable": 3,
    "high":      4,
    "very_high": 5,
}

# Geo-location source identifier (used to group map entities)
GEO_LOCATION_SOURCE = f"{DOMAIN}_eaws"
