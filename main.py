"""출퇴근 뉴스 시황 알림: 날씨 + 경제/IT·AI 헤드라인 → ntfy 폰 알림."""
import argparse
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

import news
import weather

KST = timezone(timedelta(hours=9))
PER_SECTION = 5
CLICK_URL = "https://news.google.com/?hl=ko&gl=KR&ceid=KR:ko"
TITLES = {"morning": "☀️ 출근 전 시황", "evening": "🌙 퇴근 후 시황"}


def slot_for(now_kst: datetime) -> str:
    return "morning" if now_kst.hour < 12 else "evening"


def _section(header: str, titles: list[str] | None) -> str:
    if titles is None:
        return f"{header}\n불러오지 못함"
    if not titles:
        return f"{header}\n새 기사 없음"
    return header + "\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(titles, 1))


def build_message(slot: str, daily: dict | None, econ: list[str] | None, ai: list[str] | None) -> tuple[str, str]:
    if daily is None:
        weather_lines = ["날씨: 불러오지 못함"]
    else:
        today, tomorrow = weather.format_day("오늘", daily, 0), weather.format_day("내일", daily, 1)
        weather_lines = [today, tomorrow] if slot == "morning" else [tomorrow, today]
    body = "\n\n".join([
        "🌤 날씨\n" + "\n".join(weather_lines),
        _section("📈 경제", econ),
        _section("🤖 IT·AI", ai),
    ])
    return TITLES[slot], body


def send(topic: str, title: str, body: str) -> None:
    payload = json.dumps({
        "topic": topic, "title": title, "message": body,
        "click": CLICK_URL, "tags": ["newspaper"],
    }).encode("utf-8")
    req = urllib.request.Request("https://ntfy.sh", data=payload,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        r.read()


def _try(label: str, fn):
    try:
        return fn()
    except Exception as e:  # 한 군데 실패해도 나머지는 보낸다
        print(f"[warn] {label} 실패: {e}", file=sys.stderr)
        return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="알림 대신 화면에 출력")
    args = parser.parse_args()

    now_utc = datetime.now(timezone.utc)
    slot = slot_for(now_utc.astimezone(KST))
    daily = _try("날씨", weather.fetch_weather)

    seen: set[str] = set()
    econ_all = _try("경제 뉴스", lambda: news.parse_feed(news.fetch(news.ECONOMY_URL), now_utc))
    ai_all = _try("IT·AI 뉴스", lambda: news.parse_feed(news.fetch(news.AI_URL), now_utc))
    econ = news.pick(econ_all, PER_SECTION, seen) if econ_all is not None else None
    ai = news.pick(ai_all, PER_SECTION, seen) if ai_all is not None else None

    title, body = build_message(slot, daily, econ, ai)
    if args.dry_run:
        sys.stdout.reconfigure(encoding="utf-8")
        print(title + "\n" + body)
        return 0
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        print("NTFY_TOPIC 환경변수가 없습니다", file=sys.stderr)
        return 1
    send(topic, title, body)
    print("sent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
