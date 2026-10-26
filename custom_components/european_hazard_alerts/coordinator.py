"""DataUpdateCoordinator for European Hazard Alerts — MeteoAlarm + multi-source EAWS."""
from __future__ import annotations

import asyncio
import logging
import unicodedata
from collections.abc import Callable
from datetime import timedelta
from math import asin, cos, radians, sin, sqrt
from xml.etree import ElementTree as ET

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, EVENT_CORE_CONFIG_UPDATE
from homeassistant.core import Event, HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    AWARENESS_LEVELS,
    AWARENESS_TYPES,
    CONF_RADIUS,
    CONF_SCAN_INTERVAL,
    CONF_TRACK_HOME,
    COUNTRY_TO_FEED,
    DEFAULT_RADIUS,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    EAWS_DANGER_LEVELS,
    METEOALARM_FEED_URL,
    NOMINATIM_HEADERS,
    NOMINATIM_URL,
)

_LOGGER = logging.getLogger(__name__)

# ── XML namespaces ────────────────────────────────────────────────────────────
_ATOM_NS = "http://www.w3.org/2005/Atom"
_CAP_NS  = "urn:oasis:names:tc:emergency:cap:1.2"

# CAP severity → MeteoAlarm level (skip green ≤ 1)
_CAP_SEVERITY_TO_LEVEL: dict[str, int] = {
    "minor":    1,
    "moderate": 2,
    "severe":   3,
    "extreme":  4,
}

# Event keyword tuples → awareness_type code
_EVENT_KEYWORDS: list[tuple[list[str], int]] = [
    (["rain-flood", "rain flood"],                  12),
    (["flood"],                                     11),
    (["avalanche", "snow slide", "lawin", "lauegi"], 9),
    (["forest fire", "wildfire", "fire"],            8),
    (["coastal", "wave", "surge", "tide"],           7),
    (["thunder", "lightning", "storm"],              3),
    (["snow", "ice", "blizzard", "freez", "glac",
      "nieve", "neu", "snø", "neige"],               2),
    (["fog", "mist", "nebl", "brouil"],              4),
    (["heat", "high temp", "warm", "calor",
      "chaleur", "varme"],                           5),
    (["cold", "low temp", "frost", "frio",
      "froid", "kalt", "kulde"],                     6),
    (["wind", "gale", "viento", "vent",
      "vind", "storm"],                              1),
    (["rain", "rainfall", "pluie",
      "regen", "lluvia", "nedbor"],                 10),
]

# ── EAWS data sources ─────────────────────────────────────────────────────────
# Each entry: (name, url, format)
# format: "caaml_json" = {"bulletins":[...]} or list
#         "caaml_json_list" = direct list
#         "caaml_xml"  = CAAML v6 XML
#         "nve"        = NVE/varsom JSON
# Sources where the URL is static (no date needed)
_EAWS_SOURCES_STATIC: list[tuple[str, str, str]] = [
    # SLF Switzerland — returns active bulletin, no date param needed
    (
        "slf_ch",
        "https://aws.slf.ch/api/bulletin/caaml/en/json",
        "caaml_json",
    ),
    # Bavaria Germany — CAAML v6 XML, always current
    (
        "lwd_by",
        "https://www.lawinenwarndienst-bayern.de/res/lawinenlage/caaml_v6_en.xml",
        "caaml_xml",
    ),
    # NVE Norway — all regions, current day (langkey 2 = English)
    (
        "nve_no",
        "https://api01.nve.no/hydrology/forecast/avalanche/v6.3.0/api/AvalancheWarningByRegion/Simple/0/en",
        "nve",
    ),
]

# Sources where Albina API requires date=YYYY-MM-DD parameter
# The URLs here are base templates — date is appended at fetch time
_EAWS_SOURCES_ALBINA: list[tuple[str, str]] = [
    # Albina — Austria (AT-02..08) + IT-32-BZ + IT-32-TN
    ("albina",  "https://api.avalanche.report/albina/api/bulletins"),
    # AINEVA — Italy (Piemonte, Valle d'Aosta, Lombardia, Veneto, FVG, Marche, MeteoMont)
    ("aineva",  "https://api.bollettini.aineva.it/albina/api/bulletins"),
    # Val d'Aran Spain
    ("aran",    "https://api.lauegi.report/albina/api/bulletins"),
]

# EAWS regions GeoJSON — single unified file with all regions
_EAWS_MICRO_REGIONS_URL = (
    "https://regions.avalanches.org/micro-regions.geojson"
)

# NVE Norway: regionId → EAWS regionID (NO_*)
_NVE_DANGER_MAP: dict[int, str] = {
    1: "low",
    2: "moderate",
    3: "considerable",
    4: "high",
    5: "very_high",
    0: "low",
}

# ── Utility ───────────────────────────────────────────────────────────────────

def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    d_lat = radians(lat2 - lat1)
    d_lon = radians(lon2 - lon1)
    a = sin(d_lat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(d_lon / 2) ** 2
    return R * 2 * asin(sqrt(max(0.0, min(1.0, a))))


def _ring_centroid(ring: list) -> tuple[float, float]:
    if not ring:
        return 0.0, 0.0
    lons = [p[0] for p in ring]
    lats = [p[1] for p in ring]
    return sum(lats) / len(lats), sum(lons) / len(lons)


def _geom_centroid(geometry: dict) -> tuple[float, float]:
    geo_type = geometry.get("type", "")
    coords = geometry.get("coordinates", [])
    if geo_type == "Polygon":
        return _ring_centroid(coords[0]) if coords else (0.0, 0.0)
    if geo_type == "MultiPolygon":
        all_lats: list[float] = []
        all_lons: list[float] = []
        for polygon in coords:
            ring = polygon[0] if polygon else []
            for p in ring:
                all_lons.append(p[0])
                all_lats.append(p[1])
        if all_lats:
            return sum(all_lats) / len(all_lats), sum(all_lons) / len(all_lons)
    return 0.0, 0.0


def _xml_text(el, ns: str, tag: str) -> str:
    child = el.find(f"{{{ns}}}{tag}")
    return (child.text or "").strip() if child is not None else ""


def _normalize_name(name: str) -> str:
    decomposed = unicodedata.normalize("NFKD", name)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(stripped.lower().replace("-", " ").split())


def _area_matches(area_desc: str, region_names: set[str]) -> bool:
    """True if a MeteoAlarm areaDesc refers to one of the location's place names."""
    for part in area_desc.split("/"):
        area = _normalize_name(part)
        if area and any(area in r or r in area for r in region_names):
            return True
    return False


def _is_expired(until: str | None, now) -> bool:
    parsed = dt_util.parse_datetime(until) if until else None
    return parsed is not None and parsed < now


def _event_to_awareness_type(event_text: str) -> int | None:
    lower = event_text.lower()
    for keywords, awt in _EVENT_KEYWORDS:
        if any(kw in lower for kw in keywords):
            return awt
    return None


# ── CAAML v6 JSON parser (shared by Albina, AINEVA, SLF, Aran) ───────────────

def _parse_caaml_bulletin(bulletin: dict) -> dict | None:
    """
    Parse one CAAML v6 bulletin object (from Albina / SLF JSON).
    Returns a normalised bulletin dict or None if unusable.
    """
    danger_ratings = bulletin.get("dangerRatings", [])
    if not danger_ratings:
        return None

    # Highest danger level across all elevation bands / time periods
    max_val = "low"
    for dr in danger_ratings:
        val = dr.get("mainValue", "low")
        if EAWS_DANGER_LEVELS.get(val, 0) > EAWS_DANGER_LEVELS.get(max_val, 0):
            max_val = val
    danger_level = EAWS_DANGER_LEVELS.get(max_val, 1)

    problems = bulletin.get("avalancheProblems", [])
    problem_types = [p["problemType"] for p in problems if p.get("problemType")]
    aspects: list[str] = []
    for p in problems:
        aspects.extend(p.get("aspects", []))

    elev_lower: int | None = None
    elev_upper: int | None = None
    for p in problems:
        elev = p.get("elevation") or {}
        lb = elev.get("lowerBound")
        ub = elev.get("upperBound")
        try:
            if lb is not None and str(lb).lstrip("-").isdigit():
                elev_lower = int(lb)
            if ub is not None and str(ub).lstrip("-").isdigit():
                elev_upper = int(ub)
        except (ValueError, TypeError):
            pass

    highlights = (
        bulletin.get("highlights")
        or (bulletin.get("avalancheActivity") or {}).get("highlights")
        or ""
    )
    valid_time = bulletin.get("validTime") or {}
    regions = bulletin.get("regions", [])

    return {
        "danger_level":      danger_level,
        "danger_level_text": max_val,
        "problem_types":     problem_types,
        "aspects":           sorted(set(aspects)),
        "elevation_lower":   elev_lower,
        "elevation_upper":   elev_upper,
        "highlights":        highlights,
        "valid_from":        valid_time.get("startTime", ""),
        "valid_until":       valid_time.get("endTime", ""),
        "regions":           regions,
    }


# ── CAAML v6 XML parser (Bavaria) ────────────────────────────────────────────

_CAAML6_NS = "http://caaml.org/Schemas/V6.0/Profiles/BulletinEAWS"
_CAAML6_CORE = "http://caaml.org/Schemas/V6.0/Core"
_GML_NS = "http://www.opengis.net/gml"


def _parse_caaml_xml(xml_text: str) -> list[dict]:
    """Parse CAAML v6 XML bulletin (Bavaria). Returns list of normalised dicts."""
    try:
        root = ET.fromstring(xml_text.strip().lstrip("\ufeff"))
    except ET.ParseError as err:
        _LOGGER.warning("CAAML XML parse error: %s", err)
        return []

    # Try both namespaced and bare element search
    bulletins: list[dict] = []

    def find_all(el, tag: str):
        """Search with multiple namespace possibilities."""
        results = el.findall(f"{{{_CAAML6_NS}}}{tag}")
        if not results:
            results = el.findall(tag)
        return results

    def text(el, tag: str) -> str:
        child = el.find(f"{{{_CAAML6_NS}}}{tag}")
        if child is None:
            child = el.find(tag)
        return (child.text or "").strip() if child is not None else ""

    for bulletin_el in root.iter(f"{{{_CAAML6_NS}}}Bulletin") or root.iter("Bulletin"):
        # Danger ratings
        max_val = "low"
        for dr_el in bulletin_el.iter(f"{{{_CAAML6_NS}}}DangerRating") or bulletin_el.iter("DangerRating"):
            mv_el = dr_el.find(f"{{{_CAAML6_NS}}}mainValue") or dr_el.find("mainValue")
            if mv_el is not None and mv_el.text:
                val = mv_el.text.strip().lower().replace(" ", "_").replace("-", "_")
                if EAWS_DANGER_LEVELS.get(val, 0) > EAWS_DANGER_LEVELS.get(max_val, 0):
                    max_val = val
        danger_level = EAWS_DANGER_LEVELS.get(max_val, 1)

        # Regions
        regions: list[dict] = []
        for region_el in bulletin_el.iter(f"{{{_CAAML6_NS}}}Region") or bulletin_el.iter("Region"):
            rid_el = region_el.find(f"{{{_CAAML6_NS}}}regionID") or region_el.find("regionID")
            nm_el = region_el.find(f"{{{_CAAML6_NS}}}name") or region_el.find("name")
            rid = (rid_el.text or "").strip() if rid_el is not None else ""
            nm  = (nm_el.text or rid).strip() if nm_el is not None else rid
            if rid:
                regions.append({"regionID": rid, "name": nm})

        if danger_level > 0:
            bulletins.append({
                "danger_level":      danger_level,
                "danger_level_text": max_val,
                "problem_types":     [],
                "aspects":           [],
                "elevation_lower":   None,
                "elevation_upper":   None,
                "highlights":        "",
                "valid_from":        "",
                "valid_until":       "",
                "regions":           regions,
            })

    return bulletins


# ── NVE/varsom Norway JSON parser ─────────────────────────────────────────────

def _parse_nve_warnings(data: list[dict]) -> list[dict]:
    """
    Parse NVE AvalancheWarningSimple list.
    Each item has: RegId, RegionId, RegionName, DangerLevel, AvalancheDanger, ...
    """
    bulletins: list[dict] = []
    for item in data:
        region_id  = str(item.get("RegionId", ""))
        region_name = item.get("RegionName", region_id)
        danger_num  = item.get("DangerLevel", 0)

        # NVE uses int 1-5
        try:
            danger_level = int(danger_num)
        except (ValueError, TypeError):
            danger_level = 0

        danger_text = _NVE_DANGER_MAP.get(danger_level, "low")
        valid_from  = item.get("ValidFrom", "")
        valid_until = item.get("ValidTo", "")

        # Map NVE regionId to EAWS region ID — NVE uses numeric IDs;
        # EAWS uses NO-xx format. We store the NVE regionName and numeric ID
        # and match centroids by the NO_ prefix in the GeoJSON.
        eaws_rid = f"NO-{region_id}"

        bulletins.append({
            "danger_level":      danger_level,
            "danger_level_text": danger_text,
            "problem_types":     [],
            "aspects":           [],
            "elevation_lower":   None,
            "elevation_upper":   None,
            "highlights":        item.get("MainText", ""),
            "valid_from":        valid_from,
            "valid_until":       valid_until,
            "regions":           [{"regionID": eaws_rid, "name": region_name}],
        })

    return bulletins


# ── Coordinator ───────────────────────────────────────────────────────────────

class EuropeanHazardCoordinator(DataUpdateCoordinator[dict]):
    """Coordinator: MeteoAlarm (CAP/Atom) + EAWS multi-source in parallel."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.track_home: bool = entry.data.get(CONF_TRACK_HOME, False)
        self.latitude: float  = entry.data[CONF_LATITUDE]
        self.longitude: float = entry.data[CONF_LONGITUDE]
        self.radius: float    = entry.data.get(CONF_RADIUS, DEFAULT_RADIUS)
        self._country_code: str | None = None
        # Normalised place names (state/county/...) of the current location for MeteoAlarm area matching
        self._region_names: set[str] = set()
        # regionID → (lat, lon) centroid from unified GeoJSON
        self._eaws_centroids: dict[str, tuple[float, float]] = {}
        self._eaws_regions_loaded = False
        self._unsub_track_home: Callable[[], None] | None = None

        if self.track_home:
            # Always start from HA's current home location, it may have
            # moved since the config entry was created (e.g. via a mobile app)
            self.latitude = hass.config.latitude
            self.longitude = hass.config.longitude

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(
                minutes=entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )

    def async_track_home(self) -> None:
        """Start tracking changes to HA's home location."""
        if not self.track_home or self._unsub_track_home:
            return

        async def _async_update_home_location(_event: Event | None = None) -> None:
            lat = self.hass.config.latitude
            lon = self.hass.config.longitude
            if (lat, lon) == (self.latitude, self.longitude):
                return
            self.latitude = lat
            self.longitude = lon
            # Location moved: country detection and nearest-region distances must be recomputed.
            # EAWS centroids are static and remain valid.
            self._country_code = None
            self._region_names = set()
            # Request a debounced refresh and let the coordinator coalesce bursts.
            self.hass.async_create_task(self.async_request_refresh())

        self._unsub_track_home = self.hass.bus.async_listen(
            EVENT_CORE_CONFIG_UPDATE, _async_update_home_location
        )

    def async_untrack_home(self) -> None:
        """Stop tracking changes to HA's home location."""
        if self._unsub_track_home:
            self._unsub_track_home()
            self._unsub_track_home = None

    # ── Main update ───────────────────────────────────────────────────────────

    async def _async_update_data(self) -> dict:
        session = async_get_clientsession(self.hass)

        if self._country_code is None:
            self._country_code = await self._get_country_code(session)

        if not self._eaws_regions_loaded:
            await self._load_eaws_regions(session)

        # Build today's date for Albina-style APIs (require date= parameter)
        from datetime import date as _date
        today = _date.today().isoformat()

        # Fetch MeteoAlarm + all EAWS sources in parallel
        tasks = (
            [self._fetch_meteoalarm(session)]
            + [
                self._fetch_eaws_source(session, name, url, fmt)
                for name, url, fmt in _EAWS_SOURCES_STATIC
            ]
            + [
                self._fetch_albina_source(session, name, base_url, today)
                for name, base_url in _EAWS_SOURCES_ALBINA
            ]
        )
        results = await asyncio.gather(*tasks, return_exceptions=True)

        raw_ma: list[dict] = []
        all_eaws_bulletins: list[dict] = []

        # results[0] = MeteoAlarm
        if isinstance(results[0], Exception):
            _LOGGER.warning("MeteoAlarm fetch error: %s", results[0])
        else:
            raw_ma = results[0]  # type: ignore[assignment]

        # results[1..] = all EAWS sources
        for res in results[1:]:
            if isinstance(res, Exception):
                _LOGGER.debug("EAWS source error: %s", res)
            elif res:
                all_eaws_bulletins.extend(res)  # type: ignore[arg-type]

        return {
            "meteoalarm":   self._process_meteoalarm(raw_ma),
            "eaws":         self._process_eaws(all_eaws_bulletins),
            "country_code": self._country_code,
        }

    # ── Country detection ─────────────────────────────────────────────────────

    async def _get_country_code(self, session) -> str | None:
        url = NOMINATIM_URL.format(lat=self.latitude, lon=self.longitude)
        try:
            async with session.get(url, headers=NOMINATIM_HEADERS, timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    address = data.get("address", {})
                    code = address.get("country_code", "").upper()
                    names: set[str] = set()
                    for key in (
                        "state", "region", "state_district", "province",
                        "county", "municipality", "city", "town",
                    ):
                        for part in str(address.get(key, "")).split("/"):
                            norm = _normalize_name(part)
                            if norm:
                                names.add(norm)
                    self._region_names = names
                    _LOGGER.debug("Detected country %s, regions %s", code, names)
                    return code
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning(
                "Nominatim reverse geocoding failed: %s: %s", type(err).__name__, err
            )
        return None

    # ── MeteoAlarm ────────────────────────────────────────────────────────────

    async def _fetch_meteoalarm(self, session) -> list[dict]:
        if not self._country_code:
            return []
        feed_slug = COUNTRY_TO_FEED.get(self._country_code)
        if not feed_slug:
            _LOGGER.debug("No MeteoAlarm feed for country %s", self._country_code)
            return []
        url = METEOALARM_FEED_URL.format(country=feed_slug)
        try:
            async with session.get(url, timeout=30) as resp:
                if resp.status != 200:
                    _LOGGER.warning("MeteoAlarm HTTP %s for %s", resp.status, url)
                    return []
                text = await resp.text()
            parsed = self._parse_atom(text)
            total = len(parsed)
            now = dt_util.utcnow()
            parsed = [w for w in parsed if not _is_expired(w.get("until"), now)]
            if self._region_names:
                parsed = [
                    w for w in parsed
                    if _area_matches(w.get("region", ""), self._region_names)
                ]
            _LOGGER.debug(
                "MeteoAlarm: %d of %d warnings relevant for %s %s",
                len(parsed), total, self._country_code, sorted(self._region_names),
            )
            return parsed
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning(
                "MeteoAlarm fetch exception: %s: %s", type(err).__name__, err
            )
            return []

    def _parse_atom(self, xml_text: str) -> list[dict]:
        """Parse MeteoAlarm legacy Atom feed using CAP namespace elements."""
        warnings: list[dict] = []
        try:
            clean = xml_text.strip().lstrip("\ufeff")
            root = ET.fromstring(clean)
        except ET.ParseError as err:
            _LOGGER.error("MeteoAlarm Atom XML parse error: %s", err)
            return []

        entries = (
            root.findall(f"{{{_ATOM_NS}}}entry") or root.findall("entry")
        )
        _LOGGER.debug("MeteoAlarm feed: %d raw entries", len(entries))

        for entry in entries:
            status = _xml_text(entry, _CAP_NS, "status")
            if status and status.lower() not in ("actual", ""):
                continue

            area_desc = _xml_text(entry, _CAP_NS, "areaDesc")
            event_str = _xml_text(entry, _CAP_NS, "event")
            severity  = _xml_text(entry, _CAP_NS, "severity").lower()
            onset_str = _xml_text(entry, _CAP_NS, "onset") or _xml_text(entry, _CAP_NS, "effective")
            exp_str   = _xml_text(entry, _CAP_NS, "expires")

            level = _CAP_SEVERITY_TO_LEVEL.get(severity)
            if level is None or level < 2:
                continue

            awt = _event_to_awareness_type(event_str)
            if awt is None:
                awt = 0  # unknown type — still count as active warning

            warnings.append({
                "awareness_type":       awt,
                "awareness_type_name":  AWARENESS_TYPES.get(awt, "unknown"),
                "awareness_level":      level,
                "awareness_level_name": AWARENESS_LEVELS.get(level, "unknown"),
                "from":        onset_str,
                "until":       exp_str,
                "region":      area_desc,
                "description": event_str,
                "severity_raw": severity,
            })
        return warnings

    def _process_meteoalarm(self, warnings: list[dict]) -> dict:
        by_type: dict[int, list[dict]] = {k: [] for k in AWARENESS_TYPES}
        max_level = 1
        for w in warnings:
            awt = w.get("awareness_type", 0)
            lvl = w.get("awareness_level", 1)
            if awt in by_type:
                by_type[awt].append(w)
            if lvl > max_level:
                max_level = lvl
        return {
            "warnings":       warnings,
            "by_type":        by_type,
            "max_level":      max_level,
            "max_level_name": AWARENESS_LEVELS.get(max_level, "green"),
            "active_count":   len(warnings),
            "has_warnings":   bool(warnings),
        }

    # ── EAWS regions GeoJSON ──────────────────────────────────────────────────

    async def _load_eaws_regions(self, session) -> None:
        """Fetch unified micro-regions GeoJSON and cache centroids. Called once."""
        try:
            async with session.get(
                _EAWS_MICRO_REGIONS_URL,
                timeout=60,
                headers={"User-Agent": "HomeAssistant-EuropeanHazardAlerts/1.0"},
            ) as resp:
                if resp.status == 200:
                    geojson = await resp.json(content_type=None)
                    for feature in geojson.get("features", []):
                        props    = feature.get("properties", {})
                        rid      = props.get("id") or props.get("regionID") or props.get("ID")
                        geometry = feature.get("geometry")
                        if rid and geometry:
                            self._eaws_centroids[rid] = _geom_centroid(geometry)
                    _LOGGER.debug(
                        "Loaded %d EAWS micro-region centroids", len(self._eaws_centroids)
                    )
                else:
                    _LOGGER.warning(
                        "EAWS regions GeoJSON HTTP %s", resp.status
                    )
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning(
                "Could not load EAWS regions GeoJSON: %s: %s", type(err).__name__, err
            )
        finally:
            self._eaws_regions_loaded = True

    # ── EAWS source fetchers ──────────────────────────────────────────────────

    async def _fetch_eaws_source(
        self, session, name: str, url: str, fmt: str
    ) -> list[dict]:
        """Fetch one EAWS source and return a list of normalised bulletin dicts."""
        try:
            async with session.get(
                url,
                timeout=30,
                headers={"User-Agent": "HomeAssistant-EuropeanHazardAlerts/1.0"},
            ) as resp:
                if resp.status != 200:
                    _LOGGER.debug("EAWS %s HTTP %s", name, resp.status)
                    return []

                if fmt == "caaml_xml":
                    text = await resp.text()
                    bulletins = _parse_caaml_xml(text)
                elif fmt == "nve":
                    data = await resp.json(content_type=None)
                    if not isinstance(data, list):
                        return []
                    bulletins = _parse_nve_warnings(data)
                else:
                    # caaml_json or caaml_json_list
                    data = await resp.json(content_type=None)
                    if fmt == "caaml_json":
                        raw_list = data.get("bulletins", []) if isinstance(data, dict) else []
                    else:
                        raw_list = data if isinstance(data, list) else []
                    bulletins = [
                        b for b in (_parse_caaml_bulletin(bul) for bul in raw_list)
                        if b is not None
                    ]

            _LOGGER.debug("EAWS %s: %d bulletins fetched", name, len(bulletins))
            return bulletins

        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("EAWS %s fetch error: %s", name, err)
            return []

    async def _fetch_albina_source(
        self, session, name: str, base_url: str, today: str
    ) -> list[dict]:
        """Fetch an Albina-compatible source that requires date= parameter."""
        url = f"{base_url}?date={today}&lang=en"
        try:
            async with session.get(
                url,
                timeout=30,
                headers={"User-Agent": "HomeAssistant-EuropeanHazardAlerts/1.0"},
            ) as resp:
                if resp.status != 200:
                    _LOGGER.debug("EAWS %s HTTP %s for %s", name, resp.status, url)
                    return []
                data = await resp.json(content_type=None)

            # Albina returns a JSON list directly
            raw_list = data if isinstance(data, list) else data.get("bulletins", []) if isinstance(data, dict) else []
            bulletins = [
                b for b in (_parse_caaml_bulletin(bul) for bul in raw_list)
                if b is not None
            ]
            _LOGGER.debug("EAWS %s: %d bulletins (date=%s)", name, len(bulletins), today)
            return bulletins

        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("EAWS %s fetch error: %s", name, err)
            return []

    # ── EAWS processing ───────────────────────────────────────────────────────

    def _process_eaws(self, all_bulletins: list[dict]) -> dict:
        """Filter bulletins by radius and find nearest/max danger."""
        nearby: list[dict] = []
        seen_regions: set[str] = set()  # deduplicate same region from multiple sources

        for bulletin in all_bulletins:
            for region in bulletin.get("regions", []):
                rid   = region.get("regionID", "")
                rname = region.get("name", rid)

                if rid in seen_regions:
                    continue

                centroid = self._eaws_centroids.get(rid)
                if centroid is None:
                    # Try prefix match for NVE (e.g. NO-3014 → NO-3014)
                    # Already formatted as NO-{regionId} above
                    continue

                rlat, rlon = centroid
                distance = _haversine(self.latitude, self.longitude, rlat, rlon)
                if distance > self.radius:
                    continue

                seen_regions.add(rid)
                nearby.append({
                    "region_id":         rid,
                    "region_name":       rname,
                    "danger_level":      bulletin["danger_level"],
                    "danger_level_text": bulletin["danger_level_text"],
                    "problem_types":     bulletin["problem_types"],
                    "aspects":           bulletin["aspects"],
                    "elevation_lower":   bulletin["elevation_lower"],
                    "elevation_upper":   bulletin["elevation_upper"],
                    "highlights":        bulletin["highlights"],
                    "latitude":          rlat,
                    "longitude":         rlon,
                    "distance_km":       round(distance, 1),
                    "valid_from":        bulletin["valid_from"],
                    "valid_until":       bulletin["valid_until"],
                })

        nearby.sort(key=lambda x: x["distance_km"])
        nearest = next((b for b in nearby if b["danger_level"] >= 1), None)
        return {
            "nearby_bulletins": nearby,
            "nearest":          nearest,
            "has_data":         bool(nearby),
            "max_danger_level": max((b["danger_level"] for b in nearby), default=0),
        }