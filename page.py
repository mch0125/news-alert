"""알림을 누르면 열리는 시황 페이지 (기사 제목 = 기사 링크)."""
from html import escape

from news import Article

_CSS = """
:root{color-scheme:light dark;--bg:#f6f5f2;--card:#fff;--fg:#1d1d1f;--muted:#6b6b70;--line:#e6e4df;--link:#1a56c9}
@media (prefers-color-scheme:dark){:root{--bg:#141416;--card:#1e1e21;--fg:#ececee;--muted:#9a9aa1;--line:#2c2c30;--link:#7fa8ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:16px/1.5 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all}
main{max-width:640px;margin:0 auto;padding:20px 16px 40px}
h1{font-size:22px;margin:0 0 2px}.updated{color:var(--muted);font-size:13px;margin:0 0 18px}
section{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin-bottom:14px}
h2{font-size:15px;margin:0 0 8px;color:var(--muted);font-weight:600}
ol{margin:0;padding-left:22px}li{padding:7px 0;border-top:1px solid var(--line)}li:first-child{border-top:0}
a{color:var(--link);text-decoration:none}a:active{opacity:.6}
.weather p{margin:2px 0}.empty{color:var(--muted);margin:0}
"""


def _items(articles: list[Article] | None) -> str:
    if articles is None:
        return '<p class="empty">불러오지 못함</p>'
    if not articles:
        return '<p class="empty">새 기사 없음</p>'
    rows = []
    for a in articles:
        title = escape(a.title)
        if a.link.startswith(("https://", "http://")):
            rows.append(f'<li><a href="{escape(a.link, quote=True)}" target="_blank" rel="noopener">{title}</a></li>')
        else:
            rows.append(f"<li>{title}</li>")
    return "<ol>" + "".join(rows) + "</ol>"


def build_archive_index(entries: list[tuple[str, str]]) -> str:
    """entries: (파일명, 표시 이름) 최신순."""
    rows = "".join(f'<li><a href="{escape(n, quote=True)}">{escape(t)}</a></li>' for n, t in entries)
    body = f"<ol>{rows}</ol>" if entries else '<p class="empty">아직 보관된 시황이 없습니다</p>'
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>지난 시황</title><style>{_CSS}</style></head>
<body><main>
<h1>지난 시황</h1><p class="updated">최근 30일 · <a href="../">최신 시황 보기</a></p>
<section>{body}</section>
</main></body></html>
"""


def build_page(title: str, stamp: str, updated: str, weather_lines: list[str],
               econ: list[Article] | None, ai: list[Article] | None,
               sports: list[Article] | None) -> str:
    weather = "".join(f"<p>{escape(line)}</p>" for line in weather_lines)
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="stamp" content="{escape(stamp, quote=True)}">
<title>{escape(title)}</title><style>{_CSS}</style></head>
<body><main>
<h1>{escape(title)}</h1><p class="updated">{escape(updated)} 업데이트 · 서울 강서구 · <a href="/news-alert/archive/">지난 시황</a></p>
<section class="weather"><h2>🌤 날씨</h2>{weather}</section>
<section><h2>📈 경제</h2>{_items(econ)}</section>
<section><h2>🤖 IT·AI</h2>{_items(ai)}</section>
<section><h2>⚽ 스포츠</h2>{_items(sports)}</section>
</main></body></html>
"""
