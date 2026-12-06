"""서울 강서구 오늘/내일 날씨 (Open-Meteo, 키 불필요)."""
import json
import urllib.request

URL = (
    "https://api.open-meteo.com/v1/forecast?latitude=37.551&longitude=126.850"
    "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
    "&timezone=Asia/Seoul&forecast_days=2"
)

# WMO 날씨 코드 → 한글
_CODES = [
    ((0,), "맑음"),
    ((1, 2), "구름 조금"),
    ((3,), "흐림"),
    ((45, 48), "안개"),
    (range(51, 58), "이슬비"),
    (range(61, 68), "비"),
    (range(71, 78), "눈"),
    (range(80, 83), "소나기"),
    ((85, 86), "눈 소나기"),
    (range(95, 100), "뇌우"),
]


def describe(code: int) -> str:
    for codes, text in _CODES:
        if code in codes:
            return text
    return "알 수 없음"


def fetch_weather(timeout: float = 15) -> dict:
    with urllib.request.urlopen(URL, timeout=timeout) as r:
        return json.load(r)["daily"]


def format_day(label: str, daily: dict, i: int) -> str:
    lo = round(daily["temperature_2m_min"][i])
    hi = round(daily["temperature_2m_max"][i])
    rain = daily["precipitation_probability_max"][i]
    rain_text = f"{rain}%" if rain is not None else "-"
    return f"{label}: {describe(daily['weather_code'][i])} {lo}°/{hi}° 강수 {rain_text}"
