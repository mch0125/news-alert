"""is.gd 단축 링크 (키 불필요). 실패하면 원래 주소를 그대로 쓴다."""
import urllib.parse
import urllib.request

API = "https://is.gd/create.php?format=simple&url="


def _fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "news-alert"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read().decode("utf-8", "replace")


def shorten(url: str, fetch=_fetch) -> str:
    try:
        short = fetch(API + urllib.parse.quote(url, safe="")).strip()
    except Exception:
        return url
    return short if short.startswith("https://is.gd/") else url
