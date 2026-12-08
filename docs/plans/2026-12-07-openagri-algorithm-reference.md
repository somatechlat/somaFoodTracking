# OpenAgri algorithm & capability reference (build natively — do not deploy their stack)

**Date:** 2026-12-07
**Decision:** We do NOT deploy the OpenAgri microservices. Weather, pest-risk, irrigation
and reporting capabilities are built as thin native Django modules. The OpenAgri repos
(Apache-2.0) are **read as algorithm reference only** — adapting the math is license-clean.
Sources: shallow clones in `/Users/macbookpro201916i964gb1tb/Documents/GitHub/openagri/`.
Everything below is extracted from that code; **when something is not in the code it is
marked "NOT IN OPENAGRI"** rather than invented.

Quick map of where each formula lives:

| Capability | Repo | File(s) |
|---|---|---|
| THI (livestock heat stress) | OpenAgri-WeatherService | `src/utils.py` |
| Spray-window heuristic | OpenAgri-WeatherService | `src/utils.py` (`evaluate_spray_conditions`, `calculate_wet_bulb`) |
| UAV flight heuristic | OpenAgri-WeatherService | `src/utils.py` (`evaluate_flight_conditions`), `src/models/uav.py` |
| GDD + phenology stages | OpenAgri-PestAndDiseaseManagement | `app/utils/gdd.py`, `scripts/gdd.md` |
| Rule-based pest risk (low/moderate/high) | OpenAgri-PestAndDiseaseManagement | `app/utils/risk_index.py`, `app/utils/rule_ops.py` |
| Fuzzy (Mamdani) 0–100 pest risk | OpenAgri-PestAndDiseaseManagement | `app/utils/fuzzy_risk.py`, `app/utils/fuzzy_config.py` |
| ETo | OpenAgri-IrrigationManagement | `app/jobs/background_tasks.py` (PyPI `eto` lib), `app/utils/omutils.py` (Open-Meteo) |
| Soil-moisture analysis | OpenAgri-IrrigationManagement | `app/utils/soil_analysis.py`, `app/core/config.py` |
| Report data requirements | OpenAgri-ReportingService | `app/api/api_v1/endpoints/report.py`, `app/schemas/*`, `app/utils/field_notebook_report.py` |
| OCSM semantics | agstack/OpenAgri-OCSM | `README.md`, `examples/*.jsonld` |

---

## 1. WEATHER

### 1.1 THI — Temperature-Humidity Index (livestock heat stress)

Faithful to `OpenAgri-WeatherService/src/utils.py:87`:

```
# RH given as percent (0-100); T in °C
function calculate_thi(T, RH):
    rh := RH / 100
    thi := 0.8*T + rh*(T - 14.4) + 46.4
    return round(thi, 2)
```

Severity bands (`classify_thi_severity`, thresholds from env
`THI_THRESHOLD_MINOR/MODERATE/SEVERE/CRITICAL`, defaults in `env.example` = 72 / 79 / 84 / 89):

```
thi >= 89 → "critical"; >= 84 → "severe"; >= 79 → "moderate"; >= 72 → "minor"; else None (no alert)
```

**Inputs SomaFood stores/fetches:** air temperature °C and relative humidity % at the
farm location (any weather source or own sensors).
**v1:** essential (tiny formula, drives a useful livestock/worker alert). The reference
URL cited in their code is a Pericoli (thermoregulation) article; the formula is the
common "THI for dairy cattle" form.

### 1.2 Chilling hours — **NOT IN OPENAGRI**

Grepped every repo (case-insensitive `chill|chilling|vernaliz|frost hours`) across `.py`
and `.md`: **zero hits**. OpenAgri does not compute chilling hours. If SomaFood needs
dormancy/chill models, that is greenfield work (the usual convention — count of hours with
0 °C < T < 7.2 °C — is *not* an OpenAgri formula; treat it as a separate decision).

### 1.3 Spray-window heuristic

Faithful to `evaluate_spray_conditions(temp, wind, precipitation, humidity, delta_t)`
(`src/utils.py:289`). Units: T °C, wind **km/h**, precipitation mm (per 3 h slot),
RH %, delta_t °C. Each factor gets a status; the overall status is the **worst**
(unsuitable > marginal > optimal).

```
function evaluate_spray(temp, wind_kmh, precip_mm, humidity, delta_t):
    # temperature: frost risk <4°C; 4-8 marginal; 8-18 optimal; 18-25 marginal (evaporation); >25 unsuitable
    t  := <4 ? UNSUITABLE : <8 ? MARGINAL : <18 ? OPTIMAL : <=25 ? MARGINAL : UNSUITABLE
    w  := <15 ? OPTIMAL : <=25 ? MARGINAL : UNSUITABLE          # wind km/h
    p  := ==0 ? OPTIMAL : <=0.1 ? MARGINAL : UNSUITABLE         # precipitation mm
    h  := (60..85) ? OPTIMAL : (45..60 or 85..95) ? MARGINAL : UNSUITABLE   # RH %
    dt := (2..8) ? OPTIMAL : (0..2 or 8..10) ? MARGINAL : UNSUITABLE       # delta-T °C
    return worst_of(t, w, p, h, dt), {temperature_status, wind_status,
            precipitation_status, humidity_status, delta_t_status}
```

**delta_t** is dry-bulb minus wet-bulb; wet-bulb uses **Stull's empirical formula**
(`calculate_wet_bulb`, `src/utils.py:213`, valid RH 5–99 %, T −20…50 °C):

```
function wet_bulb_stull(T, RH):     # T °C, RH percent
    Tw := T*atan(0.151977*sqrt(RH + 8.313659))
          + atan(T + RH) - atan(RH - 1.676331)
          + 0.00391838*RH^1.5 * atan(0.023101*RH) - 4.686035
    return Tw
delta_t := T - wet_bulb_stull(T, RH)
```

**Inputs:** forecast T, RH, wind speed (m/s → ×3.6 = km/h), rain (mm per 3 h), from
OpenWeatherMap 5-day/3-hour forecast (see §1.5) or Open-Meteo hourly.
**v1:** essential (pure threshold logic on data we already fetch).

### 1.4 UAV flight-window heuristic

Model specs are data, not code (`src/models/uav.py`: `min_operating_temp`,
`max_operating_temp`, `max_wind_speed`, `precipitation_tolerance`; seeded from a CSV via
`load_uavs_from_csv`). Decision logic, faithful to `evaluate_flight_conditions`
(`src/utils.py:243`; note the source has dead duplicate checks after the first three —
this is the effective logic):

```
function evaluate_flight(uav, temp, wind_kmh, rain_mm, precip_prob):
    if temp < uav.min_operating_temp or temp > uav.max_operating_temp: return NOT_OK
    if wind_kmh > uav.max_wind_speed or rain_mm > uav.precipitation_tolerance: return NOT_OK
    if wind_kmh >= 0.8*uav.max_wind_speed or rain_mm > 0: return MARGINAL
    if precip_prob > 0.7 and uav.precipitation_tolerance == 0: return MARGINAL
    if precip_prob > 0.7 and 0.8*uav.precipitation_tolerance <= rain_mm: return MARGINAL
    return OK
```

Statuses: `OK | MARGINAL | NOT OK`. **Deferrable for v1** unless drone ops matter — it is
a per-drone threshold table, trivially a Django model + this function later.

### 1.5 Input data sources — exact API calls (verified in code)

**OpenWeatherMap** (legacy path, needs `OPENWEATHERMAP_API_KEY`):
`OpenWeatherMap.properties` in `src/external_services/openweathermap.py` pins:

- Base: `http://api.openweathermap.org/data/2.5`, docs `https://openweathermap.org/forecast5`
- Request (verified): `GET {base}/forecast?units=metric&lat={lat}&lon={lon}&appid={KEY}`
- Response fields used (`extracted_schema`): `dt` (unix s), `main.temp` (°C),
  `main.humidity` (%), `wind.speed` (m/s), `wind.deg`, `pop` (precip probability 0–1),
  `rain.3h` (mm). Forecast granularity 3 h; `dt_txt` used for spray timestamps.
- Current-weather endpoint (`/api/data/weather` wrapper) returns OWM-shaped
  `data: {weather[], main{temp,pressure,humidity}, wind{speed}, dt}` (per `API.md`; the
  exact OWM URL for that path was not verified in code — assume `/data/2.5/weather`).

**Open-Meteo** (no key; used by the newer v1 endpoints and both agronomy services):

- Forecast: `https://api.open-meteo.com/v1/forecast?latitude&longitude&hourly=<vars>&forecast_days=N&past_days=0`
  (`src/external_services/openmeteo.py`). Hourly vars used by WeatherService:
  `temperature_2m, relative_humidity_2m, dew_point_2m, apparent_temperature, precipitation,
  rain, snowfall, snow_depth, pressure_msl, surface_pressure, cloud_cover, wind_speed_10m,
  wind_direction_10m, wind_gusts_10m, visibility, uv_index`. Daily irrigation forecast vars
  (documented in `forecast.py`): `precipitation_sum, precipitation_probability_max,
  temperature_2m_min, temperature_2m_max, et0_fao_evapotranspiration`.
- History: `https://archive-api.open-meteo.com/v1/archive?latitude&longitude&hourly=<vars>&timezone=auto&start_date&end_date`.
- PDM forecast fetch (`app/utils/data.py`):
  `https://api.open-meteo.com/v1/forecast?latitude&longitude&hourly=temperature_2m,relative_humidity_2m,precipitation&forecast_days=N`
  → aggregated to daily (see §2.3).
- Irrigation history ETo: `https://historical-forecast-api.open-meteo.com/v1/forecast?...&daily=et0_fao_evapotranspiration`.

**Agromonitoring: NOT FOUND** in any repo (zero grep hits). Don't plan around it.

**Minimal SomaFood fields:** per Facility: `latitude/longitude` (have), a cached forecast
store (timestamp, temp, humidity, wind_ms, rain_mm, pop), and optional per-UAV spec table.

---

## 2. PEST & DISEASE

PDM has **two engines**. Both consume weather rows (hourly or daily aggregates) and pest
definitions. Weather row fields (PDM `data` model / API.md):
`date, time, atmospheric_temperature, atmospheric_temperature_daily_min/max/average,
atmospheric_relative_humidity, atmospheric_pressure, precipitation, average_wind_speed,
wind_direction, wind_gust, leaf_relative_humidity, leaf_temperature, leaf_wetness,
soil_temperature_10cm..60cm, solar_irradiance_copernicus`.

### 2.1 GDD + phenology gates (shared foundation) — essential for v1

Faithful to `app/utils/gdd.py` (`daily_degree_days`) and `scripts/gdd.md`:

```
# Simple average method; base is the pest's base_gdd (e.g. Colorado potato beetle: base 0)
function daily_gdd(t_max, t_min, base):
    if t_max is null or t_min is null: return NONE      # 0°C is a value, not "missing"
    return max(0, (t_max + t_min)/2 - base)

accumulate per pest:  acc += daily_gdd(...) per day → "accumulated_gdd"
stage_descriptor: the gdd_points interval [start, end) containing acc
    (e.g. [0,120)="Not susceptible", [120,185)="Most effective time to apply Btt", ...)
    last matching interval wins if overlapping; none matches → "No defined descriptor…"
```

Season handling (fuzzy engine): GDD accumulators reset on `GDD_RESET_MONTH` (default 1 =
January); season key = year if reset month is 1, else `year if month >= reset else year-1`
(`_gdd_season_key`, `fuzzy_risk.py`). Annual reference GDD:
mean total of "complete" seasons (≥350 days of data), else the latest season's total
scaled `× 365/days_observed` (`gdd_annual_ref_{base}`).

**Pest model shape to store** (from `POST /api/v1/disease/`, `scripts/gdd.md`):
`{name, eppo_code, base_gdd, description, gdd_points: [{start, end, description}]}`.

### 2.2 Engine A — rule/threshold levels (low/moderate/high) — essential for v1

Faithful to `risk_index.py` + `rule_ops.py`. A **rule** = list of AND-conditions
`{unit, operator, value}` over weather columns (operators `> >= < <= == !=` from a fixed
table — never `eval`), plus a `probability_value` in {low, moderate, high}.

```
for each weather row (hour or day):
    level := "low"                       # NO_RULE_LEVEL
    for rule in pest_model.rules:        # DB order
        if all conditions true on this row:
            level := rule.probability_value   # LAST matching rule wins (stored-data path)
    # weather-data path variant: keep the HIGHEST matching level (low=1,moderate=2,high=3)
emit: {timestamp, pest, level}           # JSON-LD PestInfestationRisk, hasSimpleResult=level
```

This engine is **categorical, not numeric** — it never produces 0–100. Example rule
(API.md): `H > 80% AND T <= 10 AND P == 10` → "Plasmopara viticola".
**v1 value:** very high — this is a transparent rules table in Django
(`Rule(PestModel, conditions JSON, probability_value)`) taking ~30 lines.

### 2.3 Engine B — fuzzy/Mamdani 0–100 daily risk — the rich engine

Faithful to `fuzzy_risk.py` / `fuzzy_config.py`. Threat-model definition =
`{bio_params, fuzzy_rules[]}` (`schemas/threat_model.py`).

**Feature engineering** (`compute_features`; input per day:
`date, temp_max, temp_min, humidity, rainfall`) — essential-for-v1 subset marked ★:

```
temp_avg       := (temp_max + temp_min)/2                      ★
for w in [3,7,14]: temp_avg_wd, humidity_wd (rolling mean); rainfall_wd (rolling sum)
rain_3d        := rolling-3d rainfall sum                      ★
wetness_h      := leaf-wetness estimate (see below)            ★ (only if wetness gates used)
wetness_3d     := rolling-3d sum of wetness_h
season_year    := year (or year-1 before GDD_RESET_MONTH)
gdd_daily_b    := max(0, temp_avg - base)  for base in {0,5,10} ∪ pest t_base
gdd_cum_b      := cumulative sum of gdd_daily_b within season_year   ★ (phenology)
gdd_annual_ref_b := mean season total (complete seasons) or scaled last season  ★ (if pheno_frac used)
vpd            := (1 - humidity/100) * 0.6108*exp(17.27*temp_avg/(temp_avg+237.3))   (deferrable)
streak_hum{60,70,80,85,90,95} := consecutive-day count with humidity >= threshold     ★ (60, 70 only)
```

Leaf-wetness estimate (`_wetness_hours`, Mills-type lookup tables; Pedro & Gillespie 1982 /
Sentelhas 2008 cited in code) — **estimated from RH and rain, no sensor needed**:

```
h_rh   := hours by mean RH band:  >=95→20h, >=85→14h, >=75→8h, >=65→4h, else 0
h_rain := hours by daily rain:    >=5mm→6h, >=1mm→4h, >=0.1mm→2h, else 0
wetness_h := min(24, h_rh + h_rain)          # per day
```

**Membership functions** (trapezoid; `FUZZY_TRANSITION_FRACTION = 0.15`):

```
trapezoid(x, a,b,c,d):  0 outside (a,d); 1 on [b,c]; linear ramps
mu_temp(t, lo,hi)      := trapezoid(t,  lo - T, lo, hi, hi + T),  T = max((hi-lo)*0.15, 1.5)
                          (hi-lo floored at 2; lo<=-900 & hi>=900 → always 1)
mu_hum(h, lo,hi)       := trapezoid(h,  lo - H, lo, hi, hi + H),  H = max(hi-lo,5)*0.15
                          (lo=0 & hi=100 → always 1)
mu_rain(r3d, rain_min) := 1 if rain_min==0 else
                          trapezoid(r3d, 0.4*rain_min, rain_min, 3*rain_min, 6*rain_min)
mu_pheno(gdd, lo,hi)   := 1 inside [lo,hi]; linear to 0 over 12% margin at each edge
                          (PHENO_FUZZY_MARGIN_FRAC = 0.12); hi>=9000 → always 1
```

**Daily score** (`score_day`) — this is the 0–100 computation:

```
function score_day(day, rules, pest_name, bio):
    # 1. lethal-temperature gates (hard zeros)
    if bio.t_lethal_max and day.temp_avg > bio.t_lethal_max: return (0, "Low", "T>lethal")
    if bio.t_lethal_min and day.temp_avg < bio.t_lethal_min: return (0, "Low", "T<lethal")

    # 2. phenology gate (GDD window; absolute lo/hi or fractions of gdd_annual_ref)
    lo, hi := bio.pheno_lo/hi  or  bio.pheno_frac_lo/hi * gdd_annual_ref   (pest t_base or 5.0)
    mu_pheno := membership_phenology(gdd_cum, lo, hi)    # → return (0, "Out of season") if 0

    # 3. input selection: pathogens (genus list: Venturia, Plasmopara, Botrytis, …)
    #    use 7-day means + 3-day rain + streak_hum70; insects use daily values + streak_hum60
    (t_eff, h_eff, r_eff, streak_col) := pathogen ? (temp_avg_7d, humidity_7d, rain_3d, "streak_hum70")
                                                  : (temp_avg,   humidity,   rain_3d, "streak_hum60")

    # 4. fuzzify + Mamdani AND = min(), aggregate rules
    activated := []
    for rule in rules:
        mu := min(mu_temp(t_eff, rule.temp_lo, rule.temp_hi),
                  mu_hum(h_eff, rule.hum_lo, rule.hum_hi),
                  mu_rain(r_eff, rule.rain_min))
        if mu > 0.01: activated.add((mu, rule.risk_score, rule.risk_label))
    if activated empty: return (0, "Low", "no active rules")

    # 5. weighted defuzzification (risk_score map: low=10, moderate/medium=40, high=80, critical=100)
    score := Σ(mu_i * score_i) / Σ(mu_i)

    # 6. humidity-streak penalty (consecutive humid days below requirement)
    min_streak := bio.min_streak or 1
    if streak < min_streak:
        factor := (min_streak >= 2) ? streak/min_streak
                                    : max(0.30, streak/min_streak)      # STREAK_MIN_FACTOR
        score *= factor

    # 7. leaf-wetness gates (Mills-type): cap score if not enough wet hours
    wh := wetness_h
    if score >= 88 and wh < bio.min_wetness_hours_critical: score = min(score, 87.9)
    if score >= 65 and wh < bio.min_wetness_hours_high:     score = min(score, 64.9)

    # 8. phenology scaling + classification
    score := min(100, round(score * mu_pheno, 1))
    class := score>=88 ? "Critical" : score>=65 ? "High" : score>=30 ? "Moderate" : "Low"
    return (score, class)
```

Bands (`fuzzy_config.py`): **0–29 Low, 30–64 Moderate, 65–87 High, 88–100 Critical**.

**Forecast method:** the same daily scoring over *forecast* weather. Sources in code:
`_openmeteo_to_daily_df` (Open-Meteo `hourly=temperature_2m,relative_humidity_2m,precipitation`,
`forecast_days` clamped to `[OPEN_METEO_MIN_FORECAST_DAYS=1, OPEN_METEO_MAX_FORECAST_DAYS=16]`,
aggregated: temp max/min, humidity mean, rain sum) and DB-past + forecast mixing for the
FarmCalendar endpoints (archive lag constant `OPEN_METEO_ARCHIVE_LAG_DAYS = 7`: days newer
than 7 are taken from the forecast API's past days). `score_from` lets earlier days only
feed accumulators/averages without emitting risk.

**Threat-model fields SomaFood must store** (per pest/disease):
`scientific_name, common_name, label, note`, `bio_params` (`t_base` default 5.0,
`t_lethal_min/max`, `t_optimal_min/max` [validated ordered but *not* used in scoring — only
lethal limits are], `min_streak`, `pheno_lo/hi` or `pheno_frac_lo/hi`, optional
`pheno_frac_ref_gdd5`, `min_wetness_hours_critical/high`), and `fuzzy_rules[]`
(`hum_lo/hi`, `temp_lo/hi`, `rain_min`, `risk_level` low/moderate/high/critical,
optional `type` "fungal"/"insect" [informational]).

**v1 scope recommendation:**
- **Essential:** daily GDD + stage descriptors (§2.1); rule engine (§2.2); fuzzy engine with
  trapezoids, min-AND, weighted defuzz, lethal gate, streak penalty, 30/65/88 bands (§2.3
  steps 1–8) on Open-Meteo daily aggregates. That is the complete faithful engine — it is
  pandas + ~200 lines, no ML.
- **Deferrable:** VPD & 3/7/14-day moving averages (only `temp_avg_7d/humidity_7d` matter —
  keep those two), `t_optimal_*` params (unused in scoring), threat-model Excel/JSON import,
  fuzzy-risk `fc/*` FarmCalendar variants, `pheno_frac_ref_gdd5` (defined but unused in
  `score_day`), pathogen genus list refinement.

---

## 3. IRRIGATION

### 3.1 ETo — what OpenAgri actually does (important)

**OpenAgri does NOT implement FAO Penman-Monteith in its own code.** Two paths exist:

1. **Nightly job** (`app/jobs/background_tasks.py`): fetches daily weather from Open-Meteo
   and computes ETo with the **PyPI package `eto==1.1.2`** — `ETo(df, lat, lon, freq="D",
   z_msl=elevation, z_u=10).eto_fao()`. That library is the FAO-56 Penman-Monteith
   implementation. Inputs per location:
   `T_min, T_max, T_mean, RH_mean, U_z (wind_speed_10m_mean, height z_u=10 m),
   P (surface_pressure_mean hPa ÷ 10 → kPa)`, plus `lat, lon, z_msl` (Open-Meteo `elevation`).
2. **History/coordinates endpoints** (`app/utils/omutils.py`): just read Open-Meteo's
   precomputed `daily.et0_fao_evapotranspiration` (mm/day) — Open-Meteo computes it with
   FAO-56 PM internally.

Kc: irrigation **crop water need = ETo × Kc**, Kc taken from FarmCalendar crop fields
`kc_init / kc_mid / kc_end` by stage (`fcutils.select_kc_field`), applied as a multiplier
(`_apply_kc`).

**Native recommendation:** call Open-Meteo `daily=et0_fao_evapotranspiration` directly for
history + forecast (identical numbers to path 2, zero math), and only implement PM
yourself if you must work offline. If implementing, the **FAO-56 reference equation**
(standard text — *this is the FAO-56 standard, not extracted from OpenAgri code*) is:

```
                  0.408·Δ·(Rn − G) + γ·(900/(T+273))·u2·(es − ea)
        ETo  =  ──────────────────────────────────────────────────────   [mm/day]
                        Δ + γ·(1 + 0.34·u2)

  Δ    = saturation vapour pressure curve slope [kPa/°C]
         = 4098 · es / (T + 237.3)              (es at mean T)
  es   = 0.6108 · exp(17.27·T/(T+237.3))        saturation vapour pressure [kPa]
  ea   = 0.6108 · exp(17.27·Tdew/(Tdew+237.3))  = es · RH_mean/100     actual v.p. [kPa]
  Rn   = net radiation at crop surface [MJ/m²/day]
  G    = soil heat flux [MJ/m²/day]  (≈ 0 for daily)
  γ    = psychrometric constant [kPa/°C] ≈ 0.665e-3 · P  (P = atmospheric pressure kPa)
  T    = mean daily air temperature at 2 m [°C]
  u2   = wind speed at 2 m [m/s]  (from u10: u2 = u10 · 4.87 / ln(67.8·10 − 5.42))
```

Their nightly-job input set matches exactly the PM input list (T_min/max/mean, RH_mean,
u2-from-u10, P, elevation, lat/lon for solar geometry in Rn). Note `ETo==1.1.2` is pinned
with "don't upgrade pandas to 3.0, the ETo lib breaks" — a reason to prefer the
Open-Meteo variable for SomaFood.

**Inputs SomaFood needs:** Facility lat/lon (+elevation, free from Open-Meteo), daily
forecast/history `et0_fao_evapotranspiration`, crop Kc values per growth stage
(`kc_init/kc_mid/kc_end` on the crop catalogue). **v1:** essential via Open-Meteo;
self-computed PM is deferrable.

### 3.2 Soil-moisture analysis (faithful to `app/utils/soil_analysis.py`)

Readings: `{dataset_id, date, soil_moisture_10..60 (%), rain (mm per interval),
temperature (°C), humidity (%)}`. Defaults from `core/config.py`:
`RAIN_THRESHOLD_MM=5, FIELD_CAPACITY_WINDOW_HOURS=24, STRESS_THRESHOLD_FRACTION=0.5,
SOIL_TYPE_DEPLETION_FRACTION=0.5, LOW_DOSE_THRESHOLD_MM=5.0, HIGH_DOSE_THRESHOLD_MM=5.0,
RAIN_ZERO_TOLERANCE=0.1, SM_IRRIGATION_JUMP_PCT=3.0, SM_GAUGE_BLACKOUT_DAYS=2,
GLOBAL_WEIGHTS={10:0.15, 20:0.20, 30:0.20, 40:0.15, 50:0.15, 60:0.15}`.

```
# --- preprocessing ---
- one row per reading; same-timestamp duplicates: last wins (stable sort)
- soil moisture 0.0 == "no reading" → NaN; ffill/bfill within a depth for FC peaks
- rain: detect cumulative tipping-bucket counters (>=90% of nonzero readings repeat the
  previous value) → convert to increments via diff().clip(lower=0); else use as-is

# --- weighted root-zone moisture (fraction of volume; readings are % → /100) ---
weighted_sm(t) := Σ_d w_d · sm_d(t)/100  /  Σ_{d present} w_d      # missing depths don't drag it down

# --- field capacity (measured) ---
rain event := maximal run of consecutive readings with rain > 0.1 mm (RAIN_ZERO_TOLERANCE)
for each rain event with total rain >= 5 mm:
    peak := per depth, max soil moisture within 24 h after the event's last reading
    candidates[depth].add(peak)
fc_measured[depth] := median(candidates[depth]) / 100
weighted_fc := weighted average of fc_measured over GLOBAL_WEIGHTS
  (None if no qualifying rain event → fall back to soil-type table)

# --- soil-type fallback (SOIL_WILTING_POINTS = [field_capacity, wilting_point] by texture) ---
sand [.091,.033] loamy_sand [.125,.055] sandy_loam [.207,.095] loam [.270,.117]
silt_loam [.330,.133] silt [.370,.110] sandy_clay_loam [.255,.148] clay_loam [.318,.197]
silty_clay_loam [.366,.208] sandy_clay [.339,.239] silty_clay [.387,.250]
clay [.396,.272] peat [.60,.24] chalk [.18,.081]

# --- root-zone thresholds ---
if soil type usable (both values, 0 < wp < fc):
    wp_fraction    := wp / fc                      # keep the soil-type ratio
    stress_frac    := 1 − 0.5·(1 − wp_fraction)    # FAO-56 depletion p=0.5 on available water
else:
    wp_fraction    := max(0.1, quantile(weighted_sm, 0.01)/fc − 0.05)   (or 0.5 baseline)
    stress_frac    := clamp(quantile(weighted_sm, 0.05)/fc, wp_fraction+0.05, 0.85) + 0.02
wilting_point  := weighted_fc × wp_fraction
stress_level   := weighted_fc × stress_frac        # moisture below this = stress

# --- events & days ---
irrigation_events (low dose):  days with 0 < daily rain sum < 5 mm
precipitation_events:          days with daily rain sum > 0
high-dose irrigation days:     days with daily rain sum >= 5 mm
    UNION soil-moisture-jump days: daily mean weighted_sm rises >= 3.0 points (pct)
        while the gauge saw no heavy rain that day, excluding heavy-rain days
        and the following SM_GAUGE_BLACKOUT_DAYS=2 days (finds irrigation the gauge missed)
stress days:       readings/days with weighted_sm < stress_level   (distinct calendar days)
saturation days:   weighted_sm > weighted_fc                        (distinct calendar days)
```

**Worked example from their tests** (`tests/test_soil_moisture_readings.py`) — rain-event
classification: 20 Sept readings 0.5 + 1.0 + 1.5 mm = **3 mm day → low-dose irrigation
event** (0 < 3 < 5); 21 Sept 2 + 3 + 1 + 2 = **8 mm → high-dose event** (≥ 5);
22 Sept dry → none. Weighted-moisture example: depths 10 cm = 20 %, 20 cm = 0 (missing),
weights 0.15/0.20 → `weighted_sm = (0.15·0.20)/(0.15) = 0.20`. Another fixture: daily
weighted moisture 10 % → 25 % → 35 % with `field_capacity=0.30, wilting_point=0.15`
asserts FC passthrough and stress/saturation detection on those values. The ETo job test
asserts values land in `0 < mm/day < 15` — no canned numeric PM example exists in the repo.

**Inputs SomaFood needs:** soil-moisture readings per depth (%), per-interval rain mm,
optional `soil_type` per Facility (table above → FC/WP), temperature/humidity. Existing
`apps/sensors` readings map straight onto these fields.
**v1:** weighted moisture, field capacity (measured), stress/saturation days, low/high-dose
event classification — essential (pure pandas). **Deferrable:** tipping-bucket auto-decode,
soil-moisture-jump irrigation detection, auto-tuned WP/stress quantile methods (use soil
type + fixed p=0.5 first).

---

## 4. REPORTING — report types and required data

Honest headline: the code produces **7 PDF report types** (`app/api/api_v1/endpoints/report.py`),
and there is **no report literally named GlobalGAP / organic / PDO / CAP** in the repo
(only one free-text "quality certification" block). Those scheme names are OpenAgri's
*pilot framing*; the PDFs are the agronomic records such schemes audit. Capture the data
below and you can generate every one natively (they use fpdf2 + OSM parcel maps).

| Report (endpoint) | Required data (from schemas + `field_notebook_report.py` / `report_context.py`) | SomaFood source |
|---|---|---|
| **Field notebook** `POST /openagri-report/field-notebook/` | Per parcel + period: all **CropProtectionOperations** (date/time, product, dose+unit, applied amount, machinery, responsible), **FertilizationOperations** (product, amount, method), **IrrigationOperations** (amount, irrigation system), **Observations** (property, result, times); farm & parcel info (name, VAT, administrator, contact, address, area, geometry for satellite map, crop text); optional **QualityCertification** `{cert_type, cert_number, cert_issuing_body, cert_issue_date, cert_expiry_date, cert_notes}`; product/machine/animal **name registers** | `Crop` + CTE events (input_application, irrigation), `directory` (org/VAT/personnel), `catalog.CropProfile`, compliance certs |
| **Irrigation report** `POST /openagri-report/irrigation-report/` | `irrigation_id` or `parcel_id` + date range; irrigation ops with `hasAppliedAmount{unit,numericValue}`, `usesIrrigationSystem`, `operatedOn`; parcel + farm context; per-hectare totals (needs parcel area) | CTE irrigation events + Facility.area_hectares |
| **Fertilization report** `.../fertilization-report/` | Same shape; plus `usesFertilizer`, `hasApplicationMethod` | CTE input_application (fertilizer) |
| **Pesticides (crop protection) report** `.../pesticides-report/` | CropProtectionOperations with `usesPesticide`, dose/unit, target, date | CTE input_application (pesticide) |
| **Compost report** `.../compost-report/` | Compost operations + raw materials (`CompostMaterial{typeName, quantityValue}`), turning ops, observations | (no compost domain in SomaFood — defer) |
| **Animal report** `.../animal-report/` | AnimalActivity/AnimalLactatingActivity records: animal `{@id, nationalID, name, sex, isCastrated, species, breed, birthdate, status}`, milk values `{unit, hasValue}`, group, parcel link | (livestock — defer unless needed) |
| **Standalone observation report** `.../standalone-observation-report/` | Manual farm info (name, municipality, administrator, vatID, contactPerson, description) + manual parcel info (address, identifier, area, lat/lng) + observation records (observedProperty, result, phenomenonTime) | manual/QA observations |

Shared rendering facts (useful specs for a native PDF): Lato font, "10 Apr 2026" dates,
times in parcel-local time (from country; UTC if unknown), per-hectare amounts **plus**
field totals, records dated after report creation marked "Planned" and excluded from
totals, OSM map with parcel outline + scale bar + attribution.

**v1:** field notebook (the GlobalGAP/organic "farm diary" evidence pack) + irrigation and
fertilization/pesticide operation reports = the audit core. Deferrable: compost, animal,
satellite imagery.

---

## 5. OCSM / GS1 semantics — export-compatibility mapping only

Reference: `OCSM/README.md`, `examples/farm-profile.jsonld`, `examples/*.jsonld`.
JSON-LD docs use `@context: "https://w3id.org/ocsm/main-context.jsonld"`, `@graph`,
`@id` IRIs (`urn:openagri:parcel:<uuid>` or HTTPS URIs), and the `identifier` property for
the application's own id (explicit OCSM guidance). Geometries: `hasGeometry { @type: Polygon,
asWKT: "POLYGON((lon lat, …))" }` — **WKT is lon-lat**. GS1 note: the OCSM repo contains no
GS1 alignment — GS1 Digital Link stays our own layer (`apps/gs1`); OCSM ↔ GS1 mapping would
be our own bridge (lot/traceability side), out of scope here.

| SomaFood | OCSM type | Field mapping |
|---|---|---|
| `Organization` (kind=farm) | `Farm` (Level 1; saref4Agri:Farm = inspire:Holding) | `name`; `vat_id`→`vatID`; `boundary` GeoJSON→`hasGeometry.asWKT`; address fields→`Address{adminUnitL1, adminUnitL2, addressArea, municipality, community, locatorName}`; `latitude/longitude`→`location` (Point) |
| `Sector` | `Site` (Level 2; foodie/inspire) | `name`/`code`→`name`/`identifier`; `parent` chain has no OCSM equivalent — keep hierarchy in SomaFood, export flat with identifiers |
| `Facility` (land master) | `Parcel` (Level 3; saref4Agri:Parcel = sdm:AgriParcel) | `code`→`identifier`; `boundary`→`hasGeometry.asWKT`; `area_hectares`→`area` (check unit per consumer: OCSM examples use m²); `soil_type`/`elevation_m`/`water_source`→default-context terms; parcel_type→Parcel subclass (e.g. `Vineyard`) when known |
| `farm.Crop` (season) | `Crop` + `CropType` (+ `hasAgriCrop` Parcel→Crop) | `crop_type`/`variety`→`CropType` name; `agroVocConcept`/`eppoConcept` when catalogue mappings exist; the *season* itself is a bundle of Activity nodes, not one node |
| CTE activity events | typed Activities/Operations: `CropPlantingActivity`, `StartCultivationActivity`, `IrrigationOperation`, `FertilizationOperation`, `CropProtectionOperation`, `CropHarvestActivity`, `EndCultivationActivity`, `CompostOperation`, `AnimalActivity` | each: `identifier`, `hasStartDatetime/hasEndDatetime`, `responsibleAgent`, `usesAgriculturalMachinery`, `hasAppliedAmount{unit,numericValue}`, `operatedOn`→Parcel, `usesFertilizer`/`usesPesticide` refs |
| `sensors` readings / weather | SOSA `Observation` (+ `ObservationCollection`) | `observedProperty` (CF names for weather), `hasFeatureOfInterest` (Parcel/Crop/Soil), `hasResult{numericValue, unit}` or `hasSimpleResult`, `resultTime`, `phenomenonTime`; forecasts typed `WeatherForecast` |
| Pest risk output | `AIPestDetectionModel` + `PestInfestationRisk` | `eppoCode`, `hasPredictedInfestationRisks[]{hasTimestamp, hasRiskLevel}` |
| ETo output | `Observation` (`ObservableProperty`+`Evaporation`, FoI `Soil`) | `hasSimpleResult` = mm/day, `resultTime` = date |

Export rule of thumb: **keep SomaFood ids in `identifier`, mint `urn:openagri:<kind>:<id>`
for `@id`, convert GeoJSON→WKT on export**. Do not import OCSM Python converters
(`OCSM/converters/`) — reimplement the two tiny helpers (GeoJSON→WKT, JSON-LD envelope) to
keep the EUPL code out of our Apache-2.0 tree. JSON-LD *data* we emit is fine.

---

## 6. Build-order checklist (native modules)

1. **Weather fetch module** (`apps/agri_weather/` or fold into `apps/sensors`): Open-Meteo
   client (history + forecast, hourly + daily incl. `et0_fao_evapotranspiration`), Redis
   cache, per-Facility centroid. *Freeze: response shapes in §1.5.*
2. **GDD + phenology** (`daily_gdd`, accumulator, stage descriptors) on stored daily
   min/max per Facility. Trivial, unlocks pest models.
3. **THI** (1 formula + 4 thresholds) and **spray heuristic** (5 threshold checks + Stull
   wet-bulb) as Django service functions with pure-function tests.
4. **Pest rules engine** (Engine A): `PestModel` + `Rule(conditions, probability_value)`
   tables; per-row level evaluation. Then the **fuzzy engine** (§2.3) behind the same
   models, feeding off Open-Meteo daily aggregates.
5. **Irrigation**: ETo series (Open-Meteo `et0_fao_evapotranspiration` × Kc per stage);
   soil-moisture analysis (weighted SM, measured field capacity, stress/saturation days,
   low/high-dose events) over `apps/sensors` readings.
6. **Field-notebook PDF** (fpdf2) from CTE events + directory data + cert block; then the
   operation reports. Keep their rendering conventions (dates, per-ha + totals, "Planned").
7. **OCSM export command** (`export_ocsm --facility <id>`) producing JSON-LD per §5 when an
   external consumer actually needs it.

**Ported constants cheat-sheet:** THI 72/79/84/89 · spray temp 4/8/18/25 °C, wind 15/25
km/h, rain 0/0.1 mm, RH 45/60/85/95 %, delta-T 0/2/8/10 · Stull wet-bulb coefficients ·
GDD `max(0,(tmax+tmin)/2−base)` · fuzzy transition 0.15, pheno margin 0.12, min μ 0.01,
streak floor 0.30, bands 30/65/88, score map 10/40/80/100 · wetness RH 65/75/85/95 →
4/8/14/20 h, rain 0.1/1/5 mm → 2/4/6 h · soil weights 10/20/30/40/50/60 = .15/.20/.20/.15/.15/.15,
FC rain event ≥ 5 mm within 24 h, jump 3.0 pts, blackout 2 days, FAO-56 depletion p = 0.5 ·
soil-type FC/WP table (14 textures).

**Explicitly NOT in OpenAgri (do not expect parity):** chilling hours; GlobalGAP/organic/
PDO/CAP-specific report templates (only generic field-notebook + operation PDFs + free-text
cert block); any FAO-PM equation in their own code (delegated to `eto` lib / Open-Meteo);
agromonitoring integration; GS1 semantics in OCSM.
