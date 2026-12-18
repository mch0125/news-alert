import json
from datetime import datetime
from pathlib import Path

from main import PAGE_URL, build_message, click_url, on_server, slot_for, wait_for_page
from news import Article

DAILY = json.loads((Path(__file__).parent / "fixtures" / "weather.json").read_text(encoding="utf-8"))["daily"]
ECON = [Article("코스피 상승", "https://x/1"), Article("환율 하락", "https://x/2")]
AI = [Article("AI 반도체 수출", "https://x/3"), Article("새 언어모델 공개", "https://x/4")]
SPORTS = [Article("두산 FA 계약", "https://x/5")]


def test_slot_for_late_morning_run_is_still_morning():
    assert slot_for(datetime(2026, 12, 7, 7, 10)) == "morning"
    assert slot_for(datetime(2026, 12, 7, 6, 40)) == "morning"


def test_slot_for_evening():
    assert slot_for(datetime(2026, 12, 7, 18, 20)) == "evening"


def test_morning_message_today_first():
    title, body = build_message("morning", DAILY, ECON, AI, SPORTS)
    assert title == "☀️ 출근 전 시황"
    assert body.index("오늘:") < body.index("내일:")
    assert "📈 경제\n1. 코스피 상승\nhttps://x/1\n2. 환율 하락\nhttps://x/2" in body
    assert "🤖 IT·AI\n1. AI 반도체 수출\nhttps://x/3\n2. 새 언어모델 공개\nhttps://x/4" in body


def test_article_without_link_shows_title_only():
    _, body = build_message("morning", DAILY, [Article("링크 없음", "")], [], [])
    assert "📈 경제\n1. 링크 없음\n\n" in body


def test_evening_message_tomorrow_first():
    title, body = build_message("evening", DAILY, ECON, AI, SPORTS)
    assert title == "🌙 퇴근 후 시황"
    assert body.index("내일:") < body.index("오늘:")


def test_weather_failure_still_sends_news():
    _, body = build_message("morning", None, ECON, AI, SPORTS)
    assert "날씨: 불러오지 못함" in body
    assert "1. 코스피 상승" in body


def test_feed_failure_marks_section():
    _, body = build_message("morning", DAILY, None, [], None)
    assert "📈 경제\n불러오지 못함" in body
    assert "🤖 IT·AI\n새 기사 없음" in body


def test_click_url_opens_that_runs_archived_page():
    assert click_url("20261213-morning.html") == PAGE_URL + "archive/20261213-morning.html"


def test_wait_for_page_returns_when_stamp_appears():
    pages = iter(["old", "old", '<meta name="stamp" content="S1">'])
    sleeps = []
    assert wait_for_page("S1", fetch=lambda: next(pages), sleep=sleeps.append, tries=5) is True
    assert len(sleeps) == 2


def test_wait_for_page_gives_up_and_tolerates_errors():
    def boom():
        raise OSError("down")
    assert wait_for_page("S1", fetch=boom, sleep=lambda s: None, tries=3) is False


POLL = '{"id":"abc123","event":"message","title":"x"}\n{"id":"zzz","event":"message"}\n'


def test_on_server_finds_sent_message():
    assert on_server("abc123", fetch=lambda: POLL) is True


def test_on_server_missing_message():
    assert on_server("nope", fetch=lambda: POLL, sleep=lambda s: None) is False


def test_on_server_tolerates_fetch_error():
    def boom():
        raise OSError("down")
    assert on_server("abc123", fetch=boom, sleep=lambda s: None) is False


def test_on_server_retries_until_message_appears():
    polls = iter(["", "", POLL])
    sleeps = []
    assert on_server("abc123", fetch=lambda: next(polls), sleep=sleeps.append, tries=5) is True
    assert len(sleeps) == 2


def test_sports_section_is_last():
    _, body = build_message("morning", DAILY, ECON, AI, SPORTS)
    assert body.endswith("⚽ 스포츠\n1. 두산 FA 계약\nhttps://x/5")
    assert body.index("🤖 IT·AI") < body.index("⚽ 스포츠")


def test_sports_failure_marks_section():
    _, body = build_message("morning", DAILY, ECON, AI, None)
    assert "⚽ 스포츠\n불러오지 못함" in body
