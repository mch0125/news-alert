# news-alert

출근 전(약 07시)·퇴근 후(약 18시)에 서울 강서구 날씨와 경제·IT(AI) 헤드라인을 ntfy 폰 알림으로 보냅니다.

- 실행: GitHub Actions가 06:00~07:50 / 17:00~18:50 KST에 10분마다 깨어나, 07:00 / 18:00 이후 첫 회차만 발송
- 수동 실행: Actions 탭 → "뉴스 시황 알림" → Run workflow
- 시황 페이지: https://mch0125.github.io/news-alert/ (알림을 누르면 열림, 기사 제목을 누르면 기사로 이동)
- 지난 시황(최근 30일): https://mch0125.github.io/news-alert/archive/ — 알림을 누르면 그 회차 페이지가 열림
- 로컬 미리보기: `python main.py --dry-run` 또는 `python main.py --build site`
- 테스트: `python -m pytest -q`
- 알림 채널: 저장소 Secret `NTFY_TOPIC`
