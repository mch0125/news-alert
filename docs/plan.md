# 출퇴근 뉴스 시황 알림 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 하루 2회(출근 전/퇴근 후) 경제·IT(AI) 헤드라인과 강서구 오늘/내일 날씨를 ntfy 폰 알림으로 보낸다.

**Architecture:** 표준 라이브러리만 쓰는 파이썬 스크립트 3개 모듈(weather, news, main). GitHub Actions가 예약 실행하고, ntfy.sh JSON 발행 API로 푸시한다.

**Tech Stack:** Python 3.12 (stdlib: urllib, xml.etree, json, email.utils), pytest(로컬 테스트), GitHub Actions, ntfy.sh

**Spec:** `docs/design.md`

## Global Constraints
- 외부 패키지 의존 없음 (실행 시). 테스트만 pytest.
- 날씨 좌표: 위도 37.551, 경도 126.850, timezone `Asia/Seoul`, Open-Meteo `daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max&forecast_days=2`
- 경제 피드: `https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=ko&gl=KR&ceid=KR:ko` (리다이렉트 따라감)
- IT·AI 피드: `https://news.google.com/rss/search?q=AI%20OR%20%EC%9D%B8%EA%B3%B5%EC%A7%80%EB%8A%A5%20OR%20IT%20when:12h&hl=ko&gl=KR&ceid=KR:ko`
- 분야별 5건, 최근 12시간 기사만, 제목 중복 제거(두 분야 사이 포함).
- 알림 제목: 아침 `☀️ 출근 전 시황`, 저녁 `🌙 퇴근 후 시황`. KST 시각이 12시 전이면 아침.
- 저녁은 내일 날씨를 먼저 표시.
- 알림 클릭 시 `https://news.google.com/?hl=ko&gl=KR&ceid=KR:ko`.
- 예약: 06:40·17:40 KST = cron `40 21 * * *`, `40 8 * * *` (UTC).
- ntfy 토픽은 Secret `NTFY_TOPIC`; 코드·로그에 출력하지 않는다.

## Review Focus
1. 피드 하나가 실패/빈 결과 → 나머지는 그대로 보내고 해당 분야에 "불러오지 못함" 표시 (Task 3 테스트).
2. 날씨 API 실패 → 뉴스만이라도 발송 (Task 3 테스트).
3. 예약 실행이 늦어져 07:10에 돌아도 아침으로 판정 (Task 3 `slot_for` 테스트).
4. 같은 기사가 두 피드에 모두 있을 때 한 번만 표시 (Task 2 테스트).
5. 제목 끝의 ` - 언론사` 꼬리 제거 후 길이가 길면 60자에서 자름 (Task 2 테스트).

---

### Task 1: 날씨 모듈

**Files:** Create `weather.py`, `tests/test_weather.py`, `tests/fixtures/weather.json`(위 API 실제 응답 형태)

**Interfaces:**
- Produces: `fetch_weather() -> dict` (API daily 블록), `describe(code: int) -> str`, `format_day(label: str, daily: dict, i: int) -> str`

- [ ] Test: `describe(0)=="맑음"`, `describe(63)=="비"`, `describe(999)=="알 수 없음"`; `format_day("오늘", fixture, 0)` == `"오늘: 이슬비 9°/11° 강수 98%"` (최저/최고 반올림 정수).
- [ ] Run `pytest tests/test_weather.py` → FAIL.
- [ ] Implement. WMO 매핑: 0 맑음, 1-2 구름 조금, 3 흐림, 45/48 안개, 51-57 이슬비, 61-67 비, 71-77 눈, 80-82 소나기, 85-86 눈 소나기, 95-99 뇌우.
- [ ] Run → PASS. Commit.

### Task 2: 뉴스 모듈

**Files:** Create `news.py`, `tests/test_news.py`, `tests/fixtures/feed.xml`(item 4개: 최근 2개, 13시간 전 1개, 중복 제목 1개)

**Interfaces:**
- Produces: `parse_feed(xml_text: str, now: datetime, max_age_h: int = 12) -> list[str]` (정리된 제목, 최신순), `pick(titles: list[str], n: int, seen: set[str]) -> list[str]` (seen 갱신), `fetch(url: str) -> str`

- [ ] Test: 오래된 기사 제외; ` - 언론사` 꼬리 제거; 60자 초과는 59자+`…`; `pick`이 seen에 있는 제목 건너뛰고 n개 반환.
- [ ] Run → FAIL. Implement (pubDate는 `email.utils.parsedate_to_datetime`). Run → PASS. Commit.

### Task 3: 메시지 조립 + 발송 (main)

**Files:** Create `main.py`, `tests/test_main.py`

**Interfaces:**
- Consumes: Task 1, 2
- Produces: `slot_for(now_kst: datetime) -> str` ("morning"|"evening"), `build_message(slot, weather: dict|None, econ: list[str]|None, ai: list[str]|None) -> tuple[str, str]` (title, body), `send(topic: str, title: str, body: str) -> None`, CLI `python main.py [--dry-run]`

- [ ] Test: `slot_for(07:10)=="morning"`, `slot_for(18:20)=="evening"`; 저녁 메시지는 "내일" 줄이 "오늘" 줄보다 먼저; `weather=None`이면 "날씨: 불러오지 못함" 포함하고 뉴스는 그대로; `econ=None`이면 "📈 경제" 아래 "불러오지 못함".
- [ ] 본문 형식: `🌤 날씨` 2줄 / 빈 줄 / `📈 경제` 번호 목록 / 빈 줄 / `🤖 IT·AI` 번호 목록.
- [ ] Implement. `send`는 `https://ntfy.sh` 에 JSON `{topic,title,message,click,tags}` POST. `--dry-run`은 콘솔 출력만. 각 fetch는 try/except로 None 처리.
- [ ] Run tests → PASS; `python main.py --dry-run` 실제 출력 확인. Commit.

### Task 4: GitHub 배포 + 예약 실행

**Files:** Create `.github/workflows/news.yml`, `README.md`, `.gitignore`

- [ ] Workflow: `schedule` 두 cron + `workflow_dispatch`; ubuntu-latest, setup-python 3.12, `python main.py`, env `NTFY_TOPIC: ${{ secrets.NTFY_TOPIC }}`.
- [ ] 비공개 저장소 `mch0125/news-alert` 생성·푸시, 무작위 토픽 생성해 Secret 등록.
- [ ] `gh workflow run` 수동 실행 → 성공 확인, 사용자 폰 수신 확인.
