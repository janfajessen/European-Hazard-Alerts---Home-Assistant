<div align="center">

# European Hazard Alerts

<img src="brands/logo@2x.png" width="450"/>


![Version](https://img.shields.io/badge/version-1.5.24-blue?style=for-the-badge)
![HA](https://img.shields.io/badge/Home%20Assistant-2024.1+-orange?style=for-the-badge&logo=home-assistant)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python)
![HACS](https://img.shields.io/badge/HACS-Custom-41bdf5?style=for-the-badge)
[![Ko-Fi](https://img.shields.io/badge/Ko--Fi-Support-teal?style=for-the-badge&logo=ko-fi)](https://ko-fi.com/janfajessen)
[![Buy Me A Coffee](https://img.shields.io/badge/Buy%20Me%20A%20Coffee-Donate-yellow?style=for-the-badge&logo=buymeacoffee)](https://www.buymeacoffee.com/janfajessen)
[![Patreon](https://img.shields.io/badge/Patreon-Support-red?style=for-the-badge&logo=patreon)](https://www.patreon.com/janfajessen)
[![GitHub Sponsors](https://img.shields.io/badge/GitHub%20Sponsors-Support-pink?style=for-the-badge&logo=githubsponsors)](https://github.com/sponsors/janfajessen)
<!--[![PayPal](https://img.shields.io/badge/PayPal-Donate-blue?style=for-the-badge&logo=paypal)](https://paypal.me/janfajessen)-->

</div>

**MeteoAlarm severe weather alerts for 38 European countries + EAWS avalanche bulletins for Alpine regions — no API key required, fully integrated in Home Assistant.**

---

## What it does

European Hazard Alerts combines **two types of European hazard data** in one integration:

| Source | Coverage | Data |
|--------|----------|------|
| [MeteoAlarm](https://meteoalarm.org) (EUMETNET) | 38 countries | 12 types of severe weather warnings |
| EAWS national services | 6 countries / 8 APIs | Detailed avalanche bulletins |

### How it differs from existing integrations

| | HA Core `meteoalarm` | **This integration** |
|---|---|---|
| Setup | YAML only | Config flow UI with map picker |
| Entities | 1 binary sensor | 22+ sensors + dynamic map pins |
| Per-type sensors | ✗ | ✓ one per hazard type |
| Severity sensor | ✗ | ✓ Yellow / Orange / Red |
| EAWS avalanche | ✗ | ✓ multi-country bulletins |
| Map geo_location | ✗ | ✓ EAWS regions pinned on map |
| Multi-instance | ✗ | ✓ |
| HACS | ✗ | ✓ |

---

## MeteoAlarm — 38 countries, 12 hazard types

### Countries covered

<table border="0" cellspacing="0" cellpadding="6" width="100%">
<tr>
<td width="20%" align="left"><sub>🇪🇸 España / Espanya / Espainia</sub></td>
<td width="20%" align="left"><sub>🇦🇩 Andorra *</sub></td>
<td width="20%" align="left"><sub>🇦🇱 Shqipëria</sub></td>
<td width="20%" align="left"><sub>🇦🇲 Հայաստան</sub></td>
<td width="20%" align="left"><sub>🇦🇹 Österreich</sub></td>
</tr>
<tr>
<td width="20%" align="left"><sub>🇧🇾 Беларусь</sub></td>
<td width="20%" align="left"><sub>🇧🇪 België / Belgique / Belgien</sub></td>
<td width="20%" align="left"><sub>🇧🇦 Bosna i Hercegovina / Босна и Херцеговина</sub></td>
<td width="20%" align="left"><sub>🇧🇬 България</sub></td>
<td width="20%" align="left"><sub>🇭🇷 Hrvatska</sub></td>
</tr>
<tr>
<td width="20%" align="left"><sub>🇨🇿 Česká republika</sub></td>
<td width="20%" align="left"><sub>🇨🇾 Κύπρος / Kıbrıs *</sub></td>
<td width="20%" align="left"><sub>🇩🇰 Danmark</sub></td>
<td width="20%" align="left"><sub>🇪🇪 Eesti **</sub></td>
<td width="20%" align="left"><sub>🇫🇴 Færøerne / Føroyar *</sub></td>
</tr>
<tr>
<td width="20%" align="left"><sub>🇫🇮 Suomi / Finland</sub></td>
<td width="20%" align="left"><sub>🇫🇷 France</sub></td>
<td width="20%" align="left"><sub>🇬🇪 საქართველო</sub></td>
<td width="20%" align="left"><sub>🇩🇪 Deutschland</sub></td>
<td width="20%" align="left"><sub>🇬🇷 Ελλάδα</sub></td>
</tr>
<tr>
<td width="20%" align="left"><sub>🇭🇺 Magyarország</sub></td>
<td width="20%" align="left"><sub>🇮🇪 Ireland / Éire **</sub></td>
<td width="20%" align="left"><sub>🇮🇸 Ísland</sub></td>
<td width="20%" align="left"><sub>🇮🇱 יִשְׂרָאֵל</sub></td>
<td width="20%" align="left"><sub>🇮🇹 Italia</sub></td>
</tr>
<tr>
<td width="20%" align="left"><sub>🇰🇿 Қазақстан *</sub></td>
<td width="20%" align="left"><sub>🇱🇻 Latvija</sub></td>
<td width="20%" align="left"><sub>🇱🇮 Liechtenstein *</sub></td>
<td width="20%" align="left"><sub>🇱🇹 Lietuva</sub></td>
<td width="20%" align="left"><sub>🇱🇺 Lëtzebuerg / Luxembourg / Luxemburg</sub></td>
</tr>
<tr>
<td width="20%" align="left"><sub>🇲🇹 Malta</sub></td>
<td width="20%" align="left"><sub>🇲🇰 Северна Македонија</sub></td>
<td width="20%" align="left"><sub>🇲🇪 Crna Gora / Črna Гора</sub></td>
<td width="20%" align="left"><sub>🇲🇨 Monaco / Mónegue *</sub></td>
<td width="20%" align="left"><sub>🇳🇱 Nederland</sub></td>
</tr>
<tr>
<td width="20%" align="left"><sub>🇳🇴 Norge / Noreg</sub></td>
<td width="20%" align="left"><sub>🇵🇱 Polska</sub></td>
<td width="20%" align="left"><sub>🇵🇹 Portugal</sub></td>
<td width="20%" align="left"><sub>🇷🇴 România</sub></td>
<td width="20%" align="left"><sub>🇷🇺 Россия</sub></td>
</tr>
<tr>
<td width="20%" align="left"><sub>🇷🇸 Gora / Црна Гора</sub></td>
<td width="20%" align="left"><sub>🇸🇲 San Marino *</sub></td>
<td width="20%" align="left"><sub>🏴󠁧󠁢󠁳󠁣󠁴󠁿 Scotland **</sub></td>
<td width="20%" align="left"><sub>🇸🇰 Slovensko</sub></td>
<td width="20%" align="left"><sub>🇸🇮 Slovenija</sub></td>
</tr>
<tr>
<td width="20%" align="left"><sub>🇸🇪 Sverige</sub></td>
<td width="20%" align="left"><sub>🇨🇭 Schweiz / Suisse / Svizzera / Svizra</sub></td>
<td width="20%" align="left"><sub>🇹🇷 Türkiye</sub></td>
<td width="20%" align="left"><sub>🇺🇦 Украïна</sub></td>
<td width="20%" align="left"><sub>🇬🇧 United Kingdom / Cymru / Alba</sub></td>
</tr>
<tr>
<td width="20%" align="left"><sub>🇻🇦 Città del Vaticano *</sub></td>
</tr>
</table>

Austria · Belgium · Bosnia & Herzegovina · Bulgaria · Croatia · Cyprus · Czech Republic · Denmark · Estonia · Finland · France · Germany · Greece · Hungary · Iceland · Ireland · Israel · Italy · Latvia · Lithuania · Luxembourg · Malta · Moldova · Montenegro · Netherlands · North Macedonia · Norway · Poland · Portugal · Romania · Serbia · Slovakia · Slovenia · **Spain** · Sweden · Switzerland · Ukraine · United Kingdom

> ⚠️ **Andorra** has a MeteoAlarm feed URL but is not an official EUMETNET member. The integration includes it — it will work if the feed is active.

### Warning types

| Code | Type | Code | Type |
|------|------|------|------|
| 1 | Wind | 7 | Coastal event |
| 2 | Snow / Ice | 8 | Forest fire |
| 3 | Thunderstorm | 9 | Avalanche |
| 4 | Fog | 10 | Rain |
| 5 | High temperature | 11 | Flooding |
| 6 | Low temperature | 12 | Rain-flood |

Severity levels: **Yellow → Orange → Red**

---

## 🏔️ EAWS Avalanche Bulletins

Avalanche data is fetched from **official national services** using open APIs. All use the CAAML v6 standard with no API key required.

### Countries and APIs with full coverage

| Country | Service | API | Regions |
|---------|---------|-----|---------|
| 🇦🇹 **Austria** (main regions) | Albina | `api.avalanche.report` | AT-02 Carinthia · AT-03 Lower Austria · AT-04 Upper Austria · AT-05 Salzburg · AT-06 Styria · AT-07 Tyrol · AT-08 Vorarlberg |
| 🇮🇹 **Italy** (South Tyrol + Trentino) | Albina | `api.avalanche.report` | IT-32-BZ · IT-32-TN |
| 🇮🇹 **Italy** (AINEVA regions) | AINEVA | `api.bollettini.aineva.it` | IT-21 Piemonte · IT-23 Valle d'Aosta · IT-25 Lombardia · IT-34 Veneto · IT-36 Friuli-VG · IT-57 Marche · IT-MeteoMont |
| 🇨🇭 **Switzerland** | SLF | `aws.slf.ch` | CH (full country) |
| 🇳🇴 **Norway** | NVE/Varsom | `api01.nve.no` | NO (all regions) |
| 🇩🇪 **Germany** (Bavaria) | LWD Bayern | `lawinenwarndienst-bayern.de` | DE-BY (6 regions) |
| 🇪🇸 **Spain** (Val d'Aran) | Lauegi | `api.lauegi.report` | ES-CT-L |

### Countries without open avalanche API

These countries are EAWS members but **do not publish machine-readable bulletin data**:

| Country | Situation |
|---------|-----------|
| 🇫🇷 **France** | Météo-France BRA requires OAuth2 registration — not keyless |
| 🇪🇸 **Spain** (Aragon, Catalonia) | AEMET/ICGC publish PDF-only bulletins |
| 🇦🇩 **Andorra** | meteo.ad is HTML-only, no API |
| 🇫🇮 **Finland** | Ilmatieteenlaitos: no open API confirmed |
| 🇬🇧 **Great Britain** | SAIS: no open JSON API |
| 🇮🇸 **Iceland** | No open API |
| 🇵🇱 **Poland** | No open API |
| 🇷🇴 **Romania** | No open API |
| 🇸🇰 **Slovakia** | No open API |
| 🇸🇮 **Slovenia** | Very limited |
| 🇨🇿 **Czechia** | No open API |

> The region **geometry** (polygons) for all 16 EAWS countries is available from `regions.avalanches.org` — this is used for map pins. But without bulletin data, pins will not appear for regions without API coverage.

### Avalanche coverage for Andorra

From **Encamp (1240m)** with a radius of 150 km, the following regions with live data are within range:

- **Val d'Aran** (ES-CT-L) — ~65 km  
- **Ariège / Haute-Garonne** (FR) — would be ~80–100 km, but France has no keyless API  
- **Lleida Pyrenees** (ES-CT) — ~90 km, but ICGC is PDF-only  

With a 250 km radius you also reach **Albina regions** (AT-07 Tyrol, IT-32-BZ South Tyrol) and **Swiss SLF** regions.

---

## Entities created per instance

### Binary Sensors (14)

| Entity | Source |
|--------|--------|
| `warning_active` — any MeteoAlarm warning active | MeteoAlarm |
| `warning_wind` | MeteoAlarm |
| `warning_snow_ice` | MeteoAlarm |
| `warning_thunderstorm` | MeteoAlarm |
| `warning_fog` | MeteoAlarm |
| `warning_high_temperature` | MeteoAlarm |
| `warning_low_temperature` | MeteoAlarm |
| `warning_coastal_event` | MeteoAlarm |
| `warning_forest_fire` | MeteoAlarm |
| `warning_avalanche` (MeteoAlarm type) | MeteoAlarm |
| `warning_rain` | MeteoAlarm |
| `warning_flooding` | MeteoAlarm |
| `warning_rain_flood` | MeteoAlarm |
| `avalanche_considerable` — EAWS danger ≥ 3 | EAWS |

### Sensors (8)

| Entity | State |
|--------|-------|
| `max_severity` | `green` / `yellow` / `orange` / `red` |
| `active_warnings` | Count |
| `monitored_country` | ISO code |
| `avalanche_danger_level` | 1–5 |
| `avalanche_danger` | `low` / `moderate` / `considerable` / `high` / `very_high` |
| `main_avalanche_problem` | `new_snow` / `wind_slab` / `persistent_weak_layers` / etc. |
| `nearest_avalanche_region` | Region name |
| `nearest_region_distance` | km |

### Geo-location entities (dynamic)

One pin per EAWS region within your radius with **danger level ≥ 2 (Moderate)**:
- Appear on the **HA map** (`/lovelace/map`)
- Listed in the **device page** alongside all other entities  
- Centroid of the official EAWS forecast region polygon  
- Icon reflects danger level: `①` → `⑤`
- Retired automatically when danger drops below 2 or region leaves radius

---

## Installation

### Via HACS (recommended)

1. HACS → Integrations → ⋮ → Custom repositories
2. Add `https://github.com/janfajessen/european_hazard_alerts` as **Integration**
3. Search "European Hazard Alerts" → Install → Restart Home Assistant

<img src="brands/icon@2x.png" width="100"/>

### Manual

1. Download the latest release ZIP
2. Extract `european_hazard_alerts/` into `/config/custom_components/`
3. Restart Home Assistant

---

## Configuration

Settings → Devices & Services → Add Integration → **European Hazard Alerts**

| Field | Default | Description |
|-------|---------|-------------|
| Instance name | `European Hazard Alerts` | Label for this instance |
| Location + radius | HA home coordinates, 200 km | Map picker. Radius controls EAWS coverage |
| Update interval | 15 min | 10–60 min |

**Multiple instances** are supported. Each creates its own device with independent entities. Duplicate locations are prevented automatically.

---

## Map card for avalanche pins

```yaml
type: map
geo_location_sources:
  - european_hazard_alerts_eaws
title: Avalanche regions
hours_to_show: 24
```

---

## Example automations

### Alert on any Orange/Red MeteoAlarm warning

```yaml
automation:
  trigger:
    - platform: state
      entity_id: sensor.european_hazard_alerts_max_severity
      to: ["orange", "red"]
  action:
    - action: notify.telegram_jan
      data:
        message: >
          ⚠️ MeteoAlarm {{ states('sensor.european_hazard_alerts_max_severity') | upper }}
```

### Alert when avalanche danger reaches Considerable (3+)

```yaml
automation:
  trigger:
    - platform: state
      entity_id: binary_sensor.european_hazard_alerts_avalanche_considerable
      to: "on"
  action:
    - action: notify.telegram_jan
      data:
        message: >
          🏔️ Avalanche {{ states('sensor.european_hazard_alerts_avalanche_danger') }}
          — {{ states('sensor.european_hazard_alerts_nearest_avalanche_region') }}
          ({{ states('sensor.european_hazard_alerts_nearest_region_distance') }} km)
```

---

## Notes

- **No API key required** for any source.
- MeteoAlarm data is **country-level** — country auto-detected via Nominatim from your coordinates.
- EAWS data is **region-level** (~100–2000 km² polygons). Pins are at polygon centroids.
- EAWS publishes during **winter season only** (approx. November–May). Sensors return `unavailable` off-season — this is normal.
- This integration provides **warnings and alerts only** — no weather forecast, no current conditions.
- All fetches run in parallel; a failing source does not affect other sources.

---

## Translations

| Language | Status |
|----------|--------|
| English (`en`) | ✅ |
| Spanish (`es`) | ✅ |
| Catalan (`ca`) | ✅ |
| French (`fr`) | ✅ |
| German (`de`) | ✅ |
| + 33 more | 🔜 Contributions welcome |

Base all translations on `strings.json`.

---

## License

MIT — see [LICENSE](LICENSE)

---

*Part of the [@janfajessen](https://github.com/janfajessen) HACS collection: `seismic_world_earthquakes` · `volcano_world` · `firms_nasa_fires` · `andorra_meteo` · `andorra_bus` · and others.*

