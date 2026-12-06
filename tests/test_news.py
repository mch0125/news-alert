from datetime import datetime, timezone
from pathlib import Path

from news import parse_feed, pick

XML = (Path(__file__).parent / "fixtures" / "feed.xml").read_text(encoding="utf-8")
NOW = datetime(2026, 12, 6, 8, 0, tzinfo=timezone.utc)


def test_parse_drops_old_and_undated_and_strips_source():
    titles = parse_feed(XML, NOW)
    assert titles[0] == "코스피 2% 상승 마감"
    assert titles[1] == "환율 1,400원 돌파"
    assert "오래된 기사" not in titles
    assert "날짜 없는 기사" not in titles


def test_parse_dedupes_same_title_within_feed():
    titles = parse_feed(XML, NOW)
    assert titles.count("코스피 2% 상승 마감") == 1


def test_parse_truncates_long_titles():
    long = parse_feed(XML, NOW)[-1]
    assert len(long) == 60
    assert long.endswith("…")


def test_pick_skips_machine_written_reports():
    assert pick(["[AI상보] KCC 승리", "진짜 AI 뉴스"], 5, set()) == ["진짜 AI 뉴스"]


def test_pick_skips_seen_and_limits():
    seen = {"b"}
    assert pick(["a", "b", "c", "d"], 2, seen) == ["a", "c"]
    assert seen == {"a", "b", "c"}
