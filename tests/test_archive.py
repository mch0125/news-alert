from datetime import date, datetime

from archive import archive_name, is_due, label, save


def test_archive_name():
    assert archive_name(datetime(2026, 12, 13, 7, 5), "morning") == "20261213-morning.html"


def test_label_is_korean_date_and_slot():
    assert label("20261213-morning.html") == "12월 13일 (일) 출근 전"
    assert label("20261210-evening.html") == "12월 10일 (목) 퇴근 후"


def test_not_due_before_target_time(tmp_path):
    assert is_due(datetime(2026, 12, 13, 6, 55), tmp_path) is False
    assert is_due(datetime(2026, 12, 13, 17, 50), tmp_path) is False


def test_due_after_target_time(tmp_path):
    assert is_due(datetime(2026, 12, 13, 7, 2), tmp_path) is True
    assert is_due(datetime(2026, 12, 13, 18, 40), tmp_path) is True


def test_not_due_when_already_sent(tmp_path):
    (tmp_path / "archive").mkdir()
    (tmp_path / "archive" / "20261213-morning.html").write_text("x", encoding="utf-8")
    assert is_due(datetime(2026, 12, 13, 7, 30), tmp_path) is False
    assert is_due(datetime(2026, 12, 13, 18, 5), tmp_path) is True


def test_save_writes_page_and_index_newest_first(tmp_path):
    save(tmp_path, "20261212-evening.html", "<p>12 저녁</p>", today=date(2026, 12, 13))
    save(tmp_path, "20261213-morning.html", "<p>13 아침</p>", today=date(2026, 12, 13))
    assert (tmp_path / "archive" / "20261213-morning.html").read_text(encoding="utf-8") == "<p>13 아침</p>"
    index = (tmp_path / "archive" / "index.html").read_text(encoding="utf-8")
    assert index.index("20261213-morning.html") < index.index("20261212-evening.html")
    assert "12월 13일 (일) 출근 전" in index


def test_save_prunes_pages_older_than_30_days(tmp_path):
    save(tmp_path, "20261101-morning.html", "old", today=date(2026, 11, 1))
    save(tmp_path, "20261113-morning.html", "keep", today=date(2026, 11, 13))
    save(tmp_path, "20261213-morning.html", "new", today=date(2026, 12, 13))
    names = sorted(p.name for p in (tmp_path / "archive").glob("2026*.html"))
    assert names == ["20261113-morning.html", "20261213-morning.html"]
    assert "20261101" not in (tmp_path / "archive" / "index.html").read_text(encoding="utf-8")


def _archived(tmp_path, name, stamp):
    (tmp_path / "archive").mkdir(exist_ok=True)
    (tmp_path / "archive" / name).write_text(f'<meta name="stamp" content="{stamp}">', encoding="utf-8")


def test_early_manual_run_does_not_count_as_sent(tmp_path):
    _archived(tmp_path, "20261213-morning.html", "20261213-002440")
    assert is_due(datetime(2026, 12, 13, 7, 5), tmp_path) is True


def test_run_after_target_counts_as_sent(tmp_path):
    _archived(tmp_path, "20261213-morning.html", "20261213-070512")
    assert is_due(datetime(2026, 12, 13, 7, 20), tmp_path) is False
