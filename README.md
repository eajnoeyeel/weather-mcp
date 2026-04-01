# Weather MCP Server

An MCP server that provides real-time US weather data via the [National Weather Service API](https://www.weather.gov/documentation/services-web-api).

## Tools

### `get_alerts`
Get active weather alerts for a US state.
- `state` (string): Two-letter US state code (e.g. `CA`, `NY`, `TX`)

### `get_forecast`
Get a weather forecast for a specific location.
- `latitude` (float): Latitude of the location
- `longitude` (float): Longitude of the location

## Notes
- US locations only (powered by the free NWS API — no API key required)
- Returns forecasts for the next 5 periods (e.g. today, tonight, tomorrow...)
