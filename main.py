"""출퇴근 뉴스 시황 알림: 날씨 + 경제/IT·AI 헤드라인 → 시황 페이지 + ntfy 폰 알림.

    python main.py --dry-run          # 화면에 출력만
    python main.py --build site       # site/index.html, site/notify.json 생성
    python main.py --send site/notify.json   # 페이지 갱신 확인 후 알림 발송
"""
import argparse
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import archive
import news
import page
import shortlink
import weather
from news import Article

KST = timezone(timedelta(hours=9))
PER_SECTION = 5
PAGE_URL = "https://mch0125.github.io/news-alert/"
TITLES = {"morning": "☀️ 출근 전 시황", "evening": "🌙 퇴근 후 시황"}


slot_for = archive.slot_for


def weather_lines(slot: str, daily: dict | None) -> list[str]:
    if daily is None:
        return ["날씨: 불러오지 못함"]
    today, tomorrow = weather.format_day("오늘", daily, 0), weather.format_day("내일", daily, 1)
    return [today, tomorrow] if slot == "morning" else [tomorrow, today]


def _section(header: str, articles: list[Article] | None) -> str:
    if articles is None:
        return f"{header}\n불러오지 못함"
    if not articles:
        return f"{header}\n새 기사 없음"
    lines = []
    for i, a in enumerate(articles, 1):
        lines.append(f"{i}. {a.title}")
        if a.link:
            lines.append(a.link)  # 아이폰 ntfy는 본문의 주소만 눌린다
    return header + "\n" + "\n".join(lines)


def build_message(slot: str, daily: dict | None, econ: list[Article] | None,
                  ai: list[Article] | None, sports: list[Article] | None) -> tuple[str, str]:
    body = "\n\n".join([
        "🌤 날씨\n" + "\n".join(weather_lines(slot, daily)),
        _section("📈 경제", econ),
        _section("🤖 IT·AI", ai),
        _section("⚽ 스포츠", sports),
    ])
    return TITLES[slot], body


def click_url(archive_file: str) -> str:
    return f"{PAGE_URL}archive/{archive_file}"  # 그 회차의 보관 페이지 (나중에 눌러도 당시 시황)


def _fetch_page(url: str) -> str:
    req = urllib.request.Request(url + f"?nocache={time.time():.0f}", headers={"Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read().decode("utf-8", "replace")


def wait_for_page(stamp: str, fetch, sleep=time.sleep, tries: int = 24, every: float = 10) -> bool:
    """새 페이지가 배포될 때까지 기다린다 (기본 최대 4분). 실패해도 알림은 보낸다."""
    marker = f'<meta name="stamp" content="{stamp}">'
    for i in range(tries):
        try:
            if marker in fetch():
                return True
        except Exception:
            pass
        if i < tries - 1:
            sleep(every)
    return False


def send(topic: str, title: str, body: str, click: str) -> None:
    payload = json.dumps({
        "topic": topic, "title": title, "message": body,
        "click": click, "tags": ["newspaper"],
    }).encode("utf-8")
    req = urllib.request.Request("https://ntfy.sh", data=payload,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)  # ntfy가 붙인 메시지 id, 시각


def _has_id(text: str, msg_id: str) -> bool:
    for line in text.splitlines():
        try:
            if json.loads(line).get("id") == msg_id:
                return True
        except ValueError:
            continue
    return False


def on_server(msg_id: str, fetch, sleep=time.sleep, tries: int = 6, every: float = 3) -> bool:
    """보낸 메시지가 ntfy 서버 보관함에 들어갔는지 확인한다 (반영까지 몇 초 걸릴 수 있다)."""
    for i in range(tries):
        try:
            if _has_id(fetch(), msg_id):
                return True
        except Exception:
            pass
        if i < tries - 1:
            sleep(every)
    return False


def _poll_topic(topic: str) -> str:
    with urllib.request.urlopen(f"https://ntfy.sh/{topic}/json?poll=1&since=10m", timeout=15) as r:
        return r.read().decode("utf-8")


def _try(label: str, fn):
    try:
        return fn()
    except Exception as e:  # 한 군데 실패해도 나머지는 보낸다
        print(f"[warn] {label} 실패: {e}", file=sys.stderr)
        return None


def collect(now_utc: datetime):
    slot = slot_for(now_utc.astimezone(KST))
    daily = _try("날씨", weather.fetch_weather)
    seen: set[str] = set()
    econ_all = _try("경제 뉴스", lambda: news.parse_feed(news.fetch(news.ECONOMY_URL), now_utc))
    ai_all = _try("IT·AI 뉴스", lambda: news.parse_feed(news.fetch(news.AI_URL), now_utc))
    econ = news.pick(econ_all, PER_SECTION, seen) if econ_all is not None else None
    ai = news.pick(ai_all, PER_SECTION, seen) if ai_all is not None else None
    sports_all = _try("스포츠 뉴스", lambda: news.parse_feed(news.fetch(news.SPORTS_URL), now_utc))
    sports = news.pick(sports_all, PER_SECTION, seen) if sports_all is not None else None
    return slot, daily, econ, ai, sports


def _short(articles: list[Article] | None) -> list[Article] | None:
    if articles is None:
        return None
    return [Article(a.title, shortlink.shorten(a.link) if a.link else "") for a in articles]


def do_build(out_dir: Path, now_utc: datetime) -> None:
    slot, daily, econ, ai, sports = collect(now_utc)
    title, body = build_message(slot, daily, _short(econ), _short(ai), _short(sports))
    now_kst = now_utc.astimezone(KST)
    stamp = now_kst.strftime("%Y%m%d-%H%M%S")
    updated = f"{now_kst.month}월 {now_kst.day}일 {now_kst:%H:%M}"
    html = page.build_page(title, stamp, updated, weather_lines(slot, daily), econ, ai, sports)
    name = archive.archive_name(now_kst, slot)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(html, encoding="utf-8")
    archive.save(out_dir, name, html, today=now_kst.date())
    (out_dir / "notify.json").write_text(
        json.dumps({"title": title, "body": body, "stamp": stamp, "archive": name}, ensure_ascii=False),
        encoding="utf-8")
    print(f"built {stamp}")


def do_send(notify_file: Path) -> int:
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        print("NTFY_TOPIC 환경변수가 없습니다", file=sys.stderr)
        return 1
    data = json.loads(notify_file.read_text(encoding="utf-8"))
    url = click_url(data["archive"])
    if not wait_for_page(data["stamp"], fetch=lambda: _fetch_page(url)):
        print("[warn] 페이지 갱신 확인 실패 — 알림은 그대로 보냅니다", file=sys.stderr)
    resp = send(topic, data["title"], data["body"], url)
    msg_id = resp.get("id", "")
    print(f"sent id={msg_id} time={resp.get('time')} expires={resp.get('expires')}")
    if not on_server(msg_id, fetch=lambda: _poll_topic(topic)):
        print("[error] ntfy 서버 보관함에서 방금 보낸 메시지를 찾지 못했습니다", file=sys.stderr)
        return 1  # 실행을 실패로 표시해 GitHub가 메일로 알려주게 한다
    print("verified on ntfy server")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true", help="화면에 출력만")
    g.add_argument("--build", metavar="DIR", help="페이지와 알림 내용 생성")
    g.add_argument("--send", metavar="NOTIFY_JSON", help="페이지 갱신 확인 후 알림 발송")
    g.add_argument("--due", metavar="SITE_DIR", help="지금 보낼 회차인지 판단 (due/skip)")
    parser.add_argument("--force", action="store_true", help="--due와 함께: 수동 실행은 항상 보냄")
    args = parser.parse_args()
    now_utc = datetime.now(timezone.utc)
    if args.due:
        due = args.force or archive.is_due(now_utc.astimezone(KST), Path(args.due))
        print("due" if due else "skip")
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
                f.write(f"due={'true' if due else 'false'}\n")
        return 0
    if args.build:
        do_build(Path(args.build), now_utc)
        return 0
    if args.send:
        return do_send(Path(args.send))
    sys.stdout.reconfigure(encoding="utf-8")
    title, body = build_message(*collect(now_utc))
    print(title + "\n" + body)
    return 0


if __name__ == "__main__":
    sys.exit(main())
