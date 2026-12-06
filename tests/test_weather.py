import json
from pathlib import Path

from weather import describe, format_day

DAILY = json.loads((Path(__file__).parent / "fixtures" / "weather.json").read_text(encoding="utf-8"))["daily"]


def test_describe_known_codes():
    assert describe(0) == "맑음"
    assert describe(63) == "비"
    assert describe(51) == "이슬비"


def test_describe_unknown_code():
    assert describe(999) == "알 수 없음"


def test_format_day_today():
    assert format_day("오늘", DAILY, 0) == "오늘: 이슬비 9°/11° 강수 98%"


def test_format_day_tomorrow():
    assert format_day("내일", DAILY, 1) == "내일: 비 8°/11° 강수 98%"
