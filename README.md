# 🌤 weather-mcp

**Local MCP server for Claude Desktop** — powered by [Open-Meteo](https://open-meteo.com/).  
Free, no API key required, no sign-up, no credit card.  
Data licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

---

## Tools available

| Tool | Description |
|---|---|
| `get_current_weather(city)` | Current conditions: temp, humidity, wind, UV, pressure, visibility |
| `get_forecast(city, days)` | Daily forecast up to 16 days: min/max, rain, wind, UV, sunrise/sunset |
| `get_hourly_forecast(city, hours)` | Hour-by-hour for next 48h: temp, precip probability, wind, UV |
| `get_air_quality(city)` | PM2.5, PM10, NO2, SO2, CO, ozone — EU and US AQI indexes |
| `get_historical_weather(city, start_date, end_date)` | Historical daily data from 1940 onward |
| `search_location(query, count)` | Geocode: city name → lat/lon, timezone, elevation, country |

---

## Installation

### 1. Clone or copy to your machine

```
C:\weather-mcp\
    server.py
    requirements.txt
    README.md
```

### 2. Install dependencies

Open a terminal (CMD or PowerShell) and run:

```bash
pip install mcp[cli] httpx
```

Or using the requirements file:

```bash
pip install -r C:\weather-mcp\requirements.txt
```

### 3. Configure Claude Desktop

Open your Claude Desktop config file:

```
%APPDATA%\Claude\claude_desktop_config.json
```

Add (or merge) the following entry inside `"mcpServers"`:

```json
{
  "mcpServers": {
    "weather": {
      "command": "python",
      "args": ["C:\\weather-mcp\\server.py"],
      "env": {}
    }
  }
}
```

> ⚠️ If you already have other MCP servers configured, just add the `"weather"` block inside the existing `"mcpServers"` object — don't replace the whole file.

### 4. Restart Claude Desktop

Fully quit and reopen Claude Desktop. The weather tools will appear automatically.

---

## Usage examples

Once installed, just talk to Claude naturally:

- *"How's the weather in Panama City right now?"*
- *"Give me the 10-day forecast for Bogotá"*
- *"What's the hourly forecast for the next 24 hours in Panama City?"*
- *"What's the air quality in Mexico City?"*
- *"What was the weather in Panama last April? (2025-04-01 to 2025-04-30)"*
- *"Search for cities named Springfield"*

---

## Data sources

Open-Meteo integrates models from:
- **ECMWF** (European Centre for Medium-Range Weather Forecasts)
- **NOAA** (US National Oceanic and Atmospheric Administration)
- **DWD** (German Weather Service)
- **Météo-France**, **JMA**, **KMA**, **UK Met Office**, **BOM**, **CMA**, and more

Resolution up to **1 km** for Central Europe, France, UK, North America.  
Global coverage at **9–11 km** for all other locations.

---

## Troubleshooting

**Claude Desktop doesn't show the weather tools**
- Verify the path in `claude_desktop_config.json` matches where you placed `server.py`
- Make sure `python` is in your system PATH (`python --version` in CMD should work)
- Fully restart Claude Desktop (quit from tray icon, not just close window)

**`ModuleNotFoundError: No module named 'mcp'`**
- Run `pip install mcp[cli] httpx` in the same Python environment Claude Desktop uses

**Location not found**
- Try a more specific city name (e.g. `"Panama City, Panama"` instead of `"Panama"`)
- Use `search_location` to find the exact name Open-Meteo expects

---

## License

Server code: MIT  
Weather data: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) — attribution to Open-Meteo required
