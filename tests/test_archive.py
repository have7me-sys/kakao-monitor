import json
from kakao_monitor.archive import archive_message
from kakao_monitor.filter import classify

def test_photo_only_empty_text_is_recorded(tmp_path):
    # A photo-only message has text == "사진", not an empty string.
    assert classify("사진")[0] == "photo-only"

def test_full_text_is_archived_not_truncated(tmp_path):
    long_text = "NG " + "x" * 2000
    msg = {"time": "오후 3:00", "sender": "Meg S", "text": long_text, "is_photo": False}
    path = archive_message(tmp_path, "구매공정 80명방", msg)
    rec = json.loads(open(path, encoding="utf-8").readline())
    assert rec["text"] == long_text
    assert len(rec["text"]) == 2003

def test_photo_message_archived_with_flag(tmp_path):
    msg = {"time": "오후 3:01", "sender": "Michael", "text": "사진", "is_photo": True}
    path = archive_message(tmp_path, "구매공정 80명방", msg)
    rec = json.loads(open(path, encoding="utf-8").readline())
    assert rec["is_photo"] is True
    assert rec["text"] == "사진"
