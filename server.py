"""
weather-mcp — Open-Meteo MCP Server for Claude Desktop
Arturo Chent / 2026
No API key required. Free for non-commercial use (CC BY 4.0).
"""

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("weather")

# ─── Base URLs ────────────────────────────────────────────────────────────────
GEO_URL      = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL  = "https://archive-api.open-meteo.com/v1/archive"
AIR_URL      = "https://air-quality-api.open-meteo.com/v1/air-quality"

# WMO weather interpretation codes → human description
WMO_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Icy fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    77: "Snow grains",
    80: "Slight showers", 81: "Moderate showers", 82: "Violent showers",
    85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


# ─── Internal helpers ─────────────────────────────────────────────────────────

async def _geocode(city: str) -> dict:
    """Resolve city name → {name, lat, lon, country, timezone, elevation}"""
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(GEO_URL, params={"name": city, "count": 1, "language": "en", "format": "json"})
        r.raise_for_status()
        data = r.json()

    if not data.get("results"):
        raise ValueError(f"Location not found: '{city}'")

    loc = data["results"][0]
    return {
        "name":      loc.get("name"),
        "country":   loc.get("country"),
        "lat":       loc["latitude"],
        "lon":       loc["longitude"],
        "timezone":  loc.get("timezone", "auto"),
        "elevation": loc.get("elevation"),
    }


async def _fetch(url: str, params: dict) -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        return r.json()


def _wmo(code: int) -> str:
    return WMO_CODES.get(code, f"Unknown (WMO {code})")


# ─── Tool 1: Current weather ──────────────────────────────────────────────────

@mcp.tool()
async def get_current_weather(city: str) -> str:
    """
    Get current weather conditions for any city.

    Args:
        city: City name (e.g. 'Panama City', 'Bogota', 'Tokyo')

    Returns a summary with temperature, feels-like, humidity, wind,
    precipitation, visibility, UV index and weather description.
    """
    loc = await _geocode(city)

    params = {
        "latitude":  loc["lat"],
        "longitude": loc["lon"],
        "timezone":  loc["timezone"],
        "current": ",".join([
            "temperature_2m",
            "apparent_temperature",
            "relative_humidity_2m",
            "precipitation",
            "rain",
            "weather_code",
            "wind_speed_10m",
            "wind_direction_10m",
            "wind_gusts_10m",
            "surface_pressure",
            "cloud_cover",
            "visibility",
            "uv_index",
            "is_day",
        ]),
    }

    data = await _fetch(FORECAST_URL, params)
    c    = data["current"]
    u    = data["current_units"]

    is_day    = c.get("is_day", 1)
    day_label = "Day" if is_day else "Night"
    desc      = _wmo(c.get("weather_code", 0))

    wind_dir = c.get("wind_direction_10m", 0)
    compass  = ["N","NE","E","SE","S","SW","W","NW"][int((wind_dir + 22.5) / 45) % 8]

    lines = [
        f"🌍 {loc['name']}, {loc['country']} ({day_label})",
        f"📍 {loc['lat']:.4f}°, {loc['lon']:.4f}° | Elevation: {loc['elevation']} m",
        f"",
        f"🌤  Conditions:     {desc}",
        f"🌡  Temperature:    {c.get('temperature_2m')} {u.get('temperature_2m')}",
        f"🤔  Feels like:     {c.get('apparent_temperature')} {u.get('apparent_temperature')}",
        f"💧  Humidity:       {c.get('relative_humidity_2m')} {u.get('relative_humidity_2m')}",
        f"🌂  Precipitation:  {c.get('precipitation')} {u.get('precipitation')} (last hour)",
        f"💨  Wind:           {c.get('wind_speed_10m')} {u.get('wind_speed_10m')} {compass} | Gusts: {c.get('wind_gusts_10m')} {u.get('wind_gusts_10m')}",
        f"🌫  Cloud cover:    {c.get('cloud_cover')} {u.get('cloud_cover')}",
        f"👁  Visibility:     {c.get('visibility')} {u.get('visibility')}",
        f"🔆  UV Index:       {c.get('uv_index')}",
        f"🌡  Pressure:       {c.get('surface_pressure')} {u.get('surface_pressure')}",
        f"",
        f"⏱  As of: {c.get('time')} ({loc['timezone']})",
        f"📊 Data: Open-Meteo (CC BY 4.0) — open-meteo.com",
    ]

    return "\n".join(lines)


# ─── Tool 2: Daily forecast ───────────────────────────────────────────────────

@mcp.tool()
async def get_forecast(city: str, days: int = 7) -> str:
    """
    Get a daily weather forecast for any city, up to 16 days ahead.

    Args:
        city: City name (e.g. 'Panama City', 'Medellin')
        days: Number of forecast days, 1–16 (default: 7)

    Returns a day-by-day table with min/max temps, precipitation,
    precipitation probability, wind, UV index and conditions.
    """
    days = max(1, min(days, 16))
    loc  = await _geocode(city)

    params = {
        "latitude":      loc["lat"],
        "longitude":     loc["lon"],
        "timezone":      loc["timezone"],
        "forecast_days": days,
        "daily": ",".join([
            "weather_code",
            "temperature_2m_max",
            "temperature_2m_min",
            "apparent_temperature_max",
            "apparent_temperature_min",
            "precipitation_sum",
            "precipitation_probability_max",
            "wind_speed_10m_max",
            "wind_gusts_10m_max",
            "uv_index_max",
            "sunrise",
            "sunset",
        ]),
    }

    data  = await _fetch(FORECAST_URL, params)
    daily = data["daily"]
    u     = data["daily_units"]

    lines = [
        f"📅 {days}-Day Forecast — {loc['name']}, {loc['country']}",
        f"📍 {loc['timezone']}",
        f"",
    ]

    for i, date in enumerate(daily["time"]):
        code    = daily["weather_code"][i]
        tmax    = daily["temperature_2m_max"][i]
        tmin    = daily["temperature_2m_min"][i]
        precip  = daily["precipitation_sum"][i]
        prob    = daily["precipitation_probability_max"][i]
        wind    = daily["wind_speed_10m_max"][i]
        gusts   = daily["wind_gusts_10m_max"][i]
        uv      = daily["uv_index_max"][i]
        sunrise = daily["sunrise"][i].split("T")[1] if "T" in daily["sunrise"][i] else daily["sunrise"][i]
        sunset  = daily["sunset"][i].split("T")[1] if "T" in daily["sunset"][i] else daily["sunset"][i]

        lines += [
            f"── {date} ──────────────────────────",
            f"  {_wmo(code)}",
            f"  🌡  {tmin}–{tmax} {u['temperature_2m_max']}  |  Feels {daily['apparent_temperature_min'][i]}–{daily['apparent_temperature_max'][i]}",
            f"  🌂  Precip: {precip} {u['precipitation_sum']} (prob {prob}%)",
            f"  💨  Wind max: {wind} {u['wind_speed_10m_max']} | Gusts: {gusts}",
            f"  🔆  UV max: {uv}  |  🌅 {sunrise} 🌇 {sunset}",
        ]

    lines += ["", "📊 Data: Open-Meteo (CC BY 4.0) — open-meteo.com"]
    return "\n".join(lines)


# ─── Tool 3: Hourly forecast ─────────────────────────────────────────────────

@mcp.tool()
async def get_hourly_forecast(city: str, hours: int = 24) -> str:
    """
    Get an hour-by-hour weather forecast for any city.

    Args:
        city:  City name
        hours: How many hours ahead to show, 1–48 (default: 24)

    Returns an hourly table with temperature, precipitation, humidity and wind.
    """
    hours = max(1, min(hours, 48))
    loc   = await _geocode(city)

    params = {
        "latitude":      loc["lat"],
        "longitude":     loc["lon"],
        "timezone":      loc["timezone"],
        "forecast_days": 2,
        "hourly": ",".join([
            "temperature_2m",
            "apparent_temperature",
            "relative_humidity_2m",
            "precipitation_probability",
            "precipitation",
            "weather_code",
            "wind_speed_10m",
            "visibility",
            "uv_index",
            "is_day",
        ]),
    }

    data   = await _fetch(FORECAST_URL, params)
    hourly = data["hourly"]
    u      = data["hourly_units"]

    lines = [
        f"🕐 Hourly Forecast — {loc['name']}, {loc['country']} (next {hours}h)",
        f"",
    ]

    for i in range(min(hours, len(hourly["time"]))):
        time_str = hourly["time"][i].replace("T", " ")
        temp     = hourly["temperature_2m"][i]
        feels    = hourly["apparent_temperature"][i]
        humidity = hourly["relative_humidity_2m"][i]
        precip_p = hourly["precipitation_probability"][i]
        precip   = hourly["precipitation"][i]
        code     = hourly["weather_code"][i]
        wind     = hourly["wind_speed_10m"][i]
        uv       = hourly["uv_index"][i]
        is_day   = hourly["is_day"][i]

        icon = "☀️" if is_day and code < 3 else "🌤" if is_day else "🌙"
        lines.append(
            f"{icon} {time_str}  {temp}{u['temperature_2m']} (feels {feels})  "
            f"💧{humidity}%  🌂{precip}mm/{precip_p}%  💨{wind}{u['wind_speed_10m']}  UV:{uv}"
            f"  — {_wmo(code)}"
        )

    lines += ["", "📊 Data: Open-Meteo (CC BY 4.0) — open-meteo.com"]
    return "\n".join(lines)


# ─── Tool 4: Air quality ──────────────────────────────────────────────────────

@mcp.tool()
async def get_air_quality(city: str) -> str:
    """
    Get current air quality data for any city.

    Args:
        city: City name

    Returns PM2.5, PM10, CO, NO2, SO2, ozone, UV index and AQI category.
    """
    loc = await _geocode(city)

    params = {
        "latitude":  loc["lat"],
        "longitude": loc["lon"],
        "timezone":  loc["timezone"],
        "current": ",".join([
            "pm2_5",
            "pm10",
            "carbon_monoxide",
            "nitrogen_dioxide",
            "sulphur_dioxide",
            "ozone",
            "uv_index",
            "aerosol_optical_depth",
            "dust",
            "european_aqi",
            "us_aqi",
        ]),
    }

    data = await _fetch(AIR_URL, params)
    c    = data["current"]
    u    = data["current_units"]

    def eu_aqi_label(aqi):
        if aqi is None: return "N/A"
        if aqi <= 20:   return f"{aqi} 🟢 Good"
        if aqi <= 40:   return f"{aqi} 🟡 Fair"
        if aqi <= 60:   return f"{aqi} 🟠 Moderate"
        if aqi <= 80:   return f"{aqi} 🔴 Poor"
        if aqi <= 100:  return f"{aqi} 🟣 Very Poor"
        return f"{aqi} ⚫ Extremely Poor"

    def us_aqi_label(aqi):
        if aqi is None: return "N/A"
        if aqi <= 50:   return f"{aqi} 🟢 Good"
        if aqi <= 100:  return f"{aqi} 🟡 Moderate"
        if aqi <= 150:  return f"{aqi} 🟠 Unhealthy for Sensitive"
        if aqi <= 200:  return f"{aqi} 🔴 Unhealthy"
        if aqi <= 300:  return f"{aqi} 🟣 Very Unhealthy"
        return f"{aqi} ⚫ Hazardous"

    lines = [
        f"💨 Air Quality — {loc['name']}, {loc['country']}",
        f"",
        f"🇪🇺 European AQI:  {eu_aqi_label(c.get('european_aqi'))}",
        f"🇺🇸 US AQI:        {us_aqi_label(c.get('us_aqi'))}",
        f"",
        f"🔬 PM2.5:          {c.get('pm2_5')} {u.get('pm2_5', 'μg/m³')}",
        f"🔬 PM10:           {c.get('pm10')} {u.get('pm10', 'μg/m³')}",
        f"🔬 Ozone (O3):     {c.get('ozone')} {u.get('ozone', 'μg/m³')}",
        f"🔬 NO2:            {c.get('nitrogen_dioxide')} {u.get('nitrogen_dioxide', 'μg/m³')}",
        f"🔬 SO2:            {c.get('sulphur_dioxide')} {u.get('sulphur_dioxide', 'μg/m³')}",
        f"🔬 CO:             {c.get('carbon_monoxide')} {u.get('carbon_monoxide', 'μg/m³')}",
        f"🔆 UV Index:       {c.get('uv_index')}",
        f"🌫  Dust:           {c.get('dust')} {u.get('dust', 'μg/m³')}",
        f"",
        f"⏱  As of: {c.get('time')} ({loc['timezone']})",
        f"📊 Data: Open-Meteo (CC BY 4.0) — open-meteo.com",
    ]

    return "\n".join(lines)


# ─── Tool 5: Historical weather ───────────────────────────────────────────────

@mcp.tool()
async def get_historical_weather(city: str, start_date: str, end_date: str) -> str:
    """
    Get historical daily weather data for any city.

    Args:
        city:       City name
        start_date: Start date in YYYY-MM-DD format
        end_date:   End date in YYYY-MM-DD format (max range: ~1 year recommended)

    Returns daily min/max temperatures, precipitation totals,
    max wind speed and dominant weather conditions.
    Note: Historical data is available from 1940-01-01 onward.
    """
    loc = await _geocode(city)

    params = {
        "latitude":   loc["lat"],
        "longitude":  loc["lon"],
        "timezone":   loc["timezone"],
        "start_date": start_date,
        "end_date":   end_date,
        "daily": ",".join([
            "weather_code",
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_sum",
            "wind_speed_10m_max",
            "wind_gusts_10m_max",
            "et0_fao_evapotranspiration",
        ]),
    }

    data  = await _fetch(ARCHIVE_URL, params)
    daily = data["daily"]
    u     = data["daily_units"]

    total_precip = sum(v for v in daily["precipitation_sum"] if v is not None)
    avg_max = sum(v for v in daily["temperature_2m_max"] if v is not None) / max(len(daily["time"]), 1)
    avg_min = sum(v for v in daily["temperature_2m_min"] if v is not None) / max(len(daily["time"]), 1)

    lines = [
        f"📜 Historical Weather — {loc['name']}, {loc['country']}",
        f"📅 {start_date} → {end_date}  ({len(daily['time'])} days)",
        f"",
        f"📊 Summary:",
        f"   Avg high:      {avg_max:.1f} {u['temperature_2m_max']}",
        f"   Avg low:       {avg_min:.1f} {u['temperature_2m_min']}",
        f"   Total precip:  {total_precip:.1f} {u['precipitation_sum']}",
        f"",
        f"── Daily breakdown ──────────────────────────────",
    ]

    for i, date in enumerate(daily["time"]):
        code   = daily["weather_code"][i]
        tmax   = daily["temperature_2m_max"][i]
        tmin   = daily["temperature_2m_min"][i]
        precip = daily["precipitation_sum"][i]
        wind   = daily["wind_speed_10m_max"][i]

        lines.append(
            f"  {date}  {tmin}–{tmax}{u['temperature_2m_max']}  "
            f"🌂{precip}{u['precipitation_sum']}  💨{wind}{u['wind_speed_10m_max']}  "
            f"— {_wmo(code)}"
        )

    lines += ["", "📊 Data: Open-Meteo (CC BY 4.0) — open-meteo.com"]
    return "\n".join(lines)


# ─── Tool 6: Location search ──────────────────────────────────────────────────

@mcp.tool()
async def search_location(query: str, count: int = 5) -> str:
    """
    Search for locations by name and get their coordinates, timezone and elevation.
    Useful when there are multiple cities with the same name.

    Args:
        query: Place name to search for
        count: Number of results to return, 1–10 (default: 5)
    """
    count = max(1, min(count, 10))

    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(GEO_URL, params={"name": query, "count": count, "language": "en", "format": "json"})
        r.raise_for_status()
        data = r.json()

    if not data.get("results"):
        return f"No locations found for '{query}'."

    lines = [f"🔍 Location search: '{query}'", ""]
    for loc in data["results"]:
        admin = loc.get("admin1", "")
        admin = f", {admin}" if admin else ""
        lines.append(
            f"  📍 {loc['name']}{admin}, {loc.get('country', '')} "
            f"({loc.get('country_code', '')})  |  "
            f"Lat: {loc['latitude']:.4f}  Lon: {loc['longitude']:.4f}  |  "
            f"Elev: {loc.get('elevation', 'N/A')} m  |  TZ: {loc.get('timezone', 'N/A')}"
        )

    return "\n".join(lines)


# ─── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run(transport="stdio")
