from news import Article
from page import build_page

ECON = [Article("코스피 <급등>", "https://news.google.com/rss/articles/abc?oc=5")]
AI = [Article("AI 뉴스", "javascript:alert(1)")]


def html(**kw):
    args = dict(title="☀️ 출근 전 시황", stamp="20261207-0645", updated="12월 7일 06:45",
                weather_lines=["오늘: 맑음 1°/8° 강수 10%", "내일: 흐림 2°/9° 강수 30%"], econ=ECON, ai=AI, sports=[Article("두산 FA 계약", "https://x/5")])
    args.update(kw)
    return build_page(**args)


def test_article_title_links_to_article():
    assert '<a href="https://news.google.com/rss/articles/abc?oc=5"' in html()
    assert "코스피 &lt;급등&gt;" in html()


def test_non_http_link_is_not_clickable():
    page = html()
    assert "javascript:" not in page
    assert "AI 뉴스" in page


def test_stamp_meta_for_freshness_check():
    assert '<meta name="stamp" content="20261207-0645">' in html()


def test_weather_and_failed_section():
    page = html(econ=None, ai=[])
    assert "오늘: 맑음 1°/8° 강수 10%" in page
    assert "불러오지 못함" in page
    assert "새 기사 없음" in page


def test_mobile_viewport():
    assert 'name="viewport"' in html()


def test_links_to_archive_list():
    assert '<a href="/news-alert/archive/">지난 시황</a>' in html()


def test_sports_section():
    page = html()
    assert "⚽ 스포츠" in page
    assert '<a href="https://x/5"' in page
