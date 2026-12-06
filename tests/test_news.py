from datetime import datetime, timezone
from pathlib import Path

from news import Article, parse_feed, pick

XML = (Path(__file__).parent / "fixtures" / "feed.xml").read_text(encoding="utf-8")
NOW = datetime(2026, 12, 6, 8, 0, tzinfo=timezone.utc)


def titles(items):
    return [a.title for a in items]


def test_parse_drops_old_and_undated_and_strips_source():
    t = titles(parse_feed(XML, NOW))
    assert t[0] == "코스피 2% 상승 마감"
    assert t[1] == "환율 1,400원 돌파"
    assert "오래된 기사" not in t
    assert "날짜 없는 기사" not in t


def test_parse_keeps_article_link():
    assert parse_feed(XML, NOW)[0].link == "https://news.example/a1"


def test_parse_dedupes_same_title_within_feed():
    assert titles(parse_feed(XML, NOW)).count("코스피 2% 상승 마감") == 1


def test_parse_truncates_long_titles():
    long = parse_feed(XML, NOW)[-1].title
    assert len(long) == 60
    assert long.endswith("…")


def A(t):
    return Article(t, "https://x/" + t)


def test_pick_skips_machine_written_reports():
    assert titles(pick([A("[AI상보] KCC 승리"), A("진짜 AI 뉴스")], 5, set())) == ["진짜 AI 뉴스"]


def test_pick_skips_seen_and_limits():
    seen = {"b"}
    assert titles(pick([A("a"), A("b"), A("c"), A("d")], 2, seen)) == ["a", "c"]
    assert seen == {"a", "b", "c"}
