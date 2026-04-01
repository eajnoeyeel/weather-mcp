from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

# FastMCP 서버 인스턴스 초기화. 
# 이 객체가 NWS API와 통신하여 날씨 정보를 제공하는 MCP(Model Context Protocol) 서버 역할을 합니다.
mcp = FastMCP("weather")

# [상수 정의]
# NWS_API_BASE: 접속할 미국 기상청(National Weather Service) API의 기본 URL
NWS_API_BASE = "https://api.weather.gov"
# USER_AGENT: API 요청 시 신원을 알리기 위한 User-Agent 헤더 (NWS API는 User-Agent를 필수로 요구함)
USER_AGENT = "weather-app/1.0"

async def make_nws_request(url: str) -> dict[str, Any] | None:
    """NWS API에 비동기 HTTP GET 요청을 보내는 공통 함수입니다."""
    # NWS API에서 요구하는 User-Agent와 JSON 데이터를 지리 정보가 포함된 형태로 받기 위한 Accept 헤더
    headers = {"User-Agent": USER_AGENT, "Accept": "application/geo+json"}
    
    # httpx.AsyncClient를 사용하여 비동기로 HTTP 요청 수행
    async with httpx.AsyncClient() as client:
        try:
            # URL로 GET 요청을 보냄 (응답을 기다리는 타임아웃은 최대 30초)
            response = await client.get(url, headers=headers, timeout=30.0)
            # 상태 코드가 200번대가 아닐 경우(에러 발생 시) 예외를 발생시킴
            response.raise_for_status()
            # 성공 시 JSON 형식의 응답 데이터를 파싱하여 딕셔너리로 반환
            return response.json()
        except Exception:
            # 예외가 발생하면 서버가 죽지 않도록 조용히 None을 반환
            return None


def format_alert(feature: dict) -> str:
    """API로부터 받은 경보(Alert) 데이터 하나(feature)를 읽기 쉬운 문자열 2형태로 포맷팅합니다."""
    props = feature["properties"]
    return f"""
Event: {props.get("event", "Unknown")}
Area: {props.get("areaDesc", "Unknown")}
Severity: {props.get("severity", "Unknown")}
Description: {props.get("description", "No description available")}
Instructions: {props.get("instruction", "No specific instructions provided")}
"""


# @mcp.tool() 데코레이터: 아래 함수를 LLM이 발견하고 사용할 수 있는 MCP '도구(Tool)'로 등록합니다.
@mcp.tool()
async def get_alerts(state: str) -> str:
    """US 주(state)에 대한 날씨 경보를 가져옵니다.

    Args:
        state: 두 자리 US state 코드 (예: CA, NY)
    """
    # 1. 요청받은 주의 날씨 경보를 조회하는 API 경로 완성
    url = f"{NWS_API_BASE}/alerts/active/area/{state}"
    # 2. API 호출
    data = await make_nws_request(url)

    # 3. 데이터가 존재하지 않거나, 기대한 'features' 배열이 없으면 에러 메시지 반환
    if not data or "features" not in data:
        return "Unable to fetch alerts or no alerts found."

    # 4. 조회는 성공했지만 경보가 없을 경우
    if not data["features"]:
        return "No active alerts for this state."

    # 5. 각 경보 객체를 문자열로 포맷팅 (리스트 컴프리헨션 사용)
    alerts = [format_alert(feature) for feature in data["features"]]
    
    # 6. 여러 경보를 구분선('\n---\n')으로 이어 붙여 하나의 문자열 결과로 반환
    return "\n---\n".join(alerts)


# 또 다른 MCP 도구로 등록: 특정 위도, 경도의 단위 일기 예보를 가져옵니다.
@mcp.tool()
async def get_forecast(latitude: float, longitude: float) -> str:
    """특정 위치의 일기 예보를 가져옵니다.

    Args:
        latitude: 위치의 위도
        longitude: 위치의 경도
    """
    # [1단계] NWS API에서는 위도/경도를 사용해 해당 지역의 정보(points)를 먼저 가져와야 합니다.
    points_url = f"{NWS_API_BASE}/points/{latitude},{longitude}"
    points_data = await make_nws_request(points_url)

    if not points_data:
        return "Unable to fetch forecast data for this location."

    # [2단계] 반환받은 points 정보 안에 실제 예보(forecast)를 조회할 수 있는 URL이 들어있습니다.
    # 해당 URL을 추출하여 다시 API를 호출합니다.
    forecast_url = points_data["properties"]["forecast"]
    forecast_data = await make_nws_request(forecast_url)

    if not forecast_data:
        return "Unable to fetch detailed forecast."

    # [3단계] 응답값에서 기간별(예: 오늘 오후, 밤, 내일 오전 등) 일기 예보 리스트를 추출
    periods = forecast_data["properties"]["periods"]
    forecasts = []
    
    # [4단계] 응답 텍스트가 너무 길어지는 것을 막기 위해 다가오는 5개의 기간(periods[:5])만 조회
    for period in periods[:5]:
        forecast = f"""
                    {period["name"]}:
                    Temperature: {period["temperature"]}°{period["temperatureUnit"]}
                    Wind: {period["windSpeed"]} {period["windDirection"]}
                    Forecast: {period["detailedForecast"]}
                    """
        forecasts.append(forecast)

    # 5. 여러 날의 예보를 구분선으로 결합하여 반환
    return "\n---\n".join(forecasts)


