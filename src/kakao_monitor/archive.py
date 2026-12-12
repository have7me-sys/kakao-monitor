"""Full original-text archive. Nothing is truncated here.

Every new message, whether it matches a keyword or not, is appended
as one JSON line to share_dir/raw/<YYYY-MM-DD>.jsonl with the full text.
The CSV / Sheets row is only a summary — the raw file is the source of truth.
"""
import json
from datetime import datetime
from pathlib import Path

def archive_message(share_dir, room, msg):
    day = datetime.now().strftime("%Y-%m-%d")
    raw_dir = Path(share_dir) / "raw" / day
    raw_dir.mkdir(parents=True, exist_ok=True)
    record = {
        "date": day,
        "time": msg.get("time", ""),
        "room": room,
        "sender": msg.get("sender", ""),
        "text": msg.get("text", ""),  # full text, no truncation
        "is_photo": bool(msg.get("is_photo")),
        "is_video": bool(msg.get("is_video")),
        "urls": msg.get("urls", []),
    }
    path = raw_dir / "messages.jsonl"
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return str(path)
