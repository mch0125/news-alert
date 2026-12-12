"""회차별 시황 보관 (gh-pages의 archive/) 과 발송 시점 판단."""
import re
from datetime import date, datetime, timedelta
from pathlib import Path

import page

KEEP_DAYS = 30
TARGET_HOUR = {"morning": 7, "evening": 18}
SLOT_NAME = {"morning": "출근 전", "evening": "퇴근 후"}
WEEKDAYS = "월화수목금토일"
_STAMP = re.compile(r'<meta name="stamp" content="\d{8}-(\d{2})\d{4}">')  # 만든 시각의 '시'


def slot_for(now_kst: datetime) -> str:
    return "morning" if now_kst.hour < 12 else "evening"


def archive_name(now_kst: datetime, slot: str) -> str:
    return f"{now_kst:%Y%m%d}-{slot}.html"


def _day(name: str) -> date:
    return datetime.strptime(name[:8], "%Y%m%d").date()


def label(name: str) -> str:
    d, slot = _day(name), name[9:].removesuffix(".html")
    return f"{d.month}월 {d.day}일 ({WEEKDAYS[d.weekday()]}) {SLOT_NAME[slot]}"


def is_due(now_kst: datetime, site_dir: Path) -> bool:
    """목표 시각(07시/18시)이 지났고, 이번 회차를 아직 안 보냈으면 True."""
    slot = slot_for(now_kst)
    if now_kst.hour < TARGET_HOUR[slot]:
        return False
    existing = site_dir / "archive" / archive_name(now_kst, slot)
    if not existing.exists():
        return True
    # 목표 시각 전에 수동 실행으로 만든 페이지는 "보냄"으로 치지 않는다
    m = _STAMP.search(existing.read_text(encoding="utf-8", errors="replace"))
    return bool(m) and int(m.group(1)) < TARGET_HOUR[slot]


def save(site_dir: Path, name: str, html: str, today: date) -> None:
    folder = site_dir / "archive"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(html, encoding="utf-8")
    cutoff = today - timedelta(days=KEEP_DAYS)
    names = []
    for p in folder.glob("[0-9]*-*.html"):
        if _day(p.name) < cutoff:
            p.unlink()
        else:
            names.append(p.name)
    names.sort(reverse=True)  # 파일명이 날짜순이라 그대로 최신순 정렬된다
    (folder / "index.html").write_text(
        page.build_archive_index([(n, label(n)) for n in names]), encoding="utf-8")
