"""구글 뉴스 RSS에서 최근 헤드라인 가져오기."""
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime

ECONOMY_URL = "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=ko&gl=KR&ceid=KR:ko"
AI_URL = (
    "https://news.google.com/rss/search?q=AI%20OR%20%EC%9D%B8%EA%B3%B5%EC%A7%80%EB%8A%A5"
    "%20OR%20IT%20when:12h&hl=ko&gl=KR&ceid=KR:ko"
)
MAX_LEN = 60
_SOURCE_TAIL = re.compile(r"\s+-\s+[^-]+$")  # 제목 끝 " - 언론사"


def fetch(url: str, timeout: float = 15) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 news-alert"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # 리다이렉트 자동 추적
        return r.read().decode("utf-8")


def _clean(title: str) -> str:
    title = _SOURCE_TAIL.sub("", title.strip())
    if len(title) > MAX_LEN:
        title = title[: MAX_LEN - 1] + "…"
    return title


def parse_feed(xml_text: str, now: datetime, max_age_h: int = 12) -> list[str]:
    cutoff = now - timedelta(hours=max_age_h)
    dated = []
    for item in ET.fromstring(xml_text).iter("item"):
        raw_title, raw_date = item.findtext("title"), item.findtext("pubDate")
        if not raw_title or not raw_date:
            continue
        try:
            published = parsedate_to_datetime(raw_date)
        except (TypeError, ValueError):
            continue
        if published >= cutoff:
            dated.append((published, _clean(raw_title)))
    dated.sort(key=lambda p: p[0], reverse=True)
    titles, seen = [], set()
    for _, t in dated:
        if t not in seen:
            seen.add(t)
            titles.append(t)
    return titles


def pick(titles: list[str], n: int, seen: set[str]) -> list[str]:
    chosen = []
    for t in titles:
        if t in seen or "AI상보" in t:  # 자동 작성된 경기·시세 기사 제외
            continue
        seen.add(t)
        chosen.append(t)
        if len(chosen) == n:
            break
    return chosen
