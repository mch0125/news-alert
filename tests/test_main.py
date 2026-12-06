import json
from datetime import datetime
from pathlib import Path

from main import build_message, slot_for

DAILY = json.loads((Path(__file__).parent / "fixtures" / "weather.json").read_text(encoding="utf-8"))["daily"]
ECON = ["코스피 상승", "환율 하락"]
AI = ["AI 반도체 수출", "새 언어모델 공개"]


def test_slot_for_late_morning_run_is_still_morning():
    assert slot_for(datetime(2026, 12, 7, 7, 10)) == "morning"
    assert slot_for(datetime(2026, 12, 7, 6, 40)) == "morning"


def test_slot_for_evening():
    assert slot_for(datetime(2026, 12, 7, 18, 20)) == "evening"


def test_morning_message_today_first():
    title, body = build_message("morning", DAILY, ECON, AI)
    assert title == "☀️ 출근 전 시황"
    assert body.index("오늘:") < body.index("내일:")
    assert "📈 경제\n1. 코스피 상승\n2. 환율 하락" in body
    assert "🤖 IT·AI\n1. AI 반도체 수출\n2. 새 언어모델 공개" in body


def test_evening_message_tomorrow_first():
    title, body = build_message("evening", DAILY, ECON, AI)
    assert title == "🌙 퇴근 후 시황"
    assert body.index("내일:") < body.index("오늘:")


def test_weather_failure_still_sends_news():
    _, body = build_message("morning", None, ECON, AI)
    assert "날씨: 불러오지 못함" in body
    assert "1. 코스피 상승" in body


def test_feed_failure_marks_section():
    _, body = build_message("morning", DAILY, None, [])
    assert "📈 경제\n불러오지 못함" in body
    assert "🤖 IT·AI\n새 기사 없음" in body
