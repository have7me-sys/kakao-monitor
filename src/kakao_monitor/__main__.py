"""kakao-monitor v1.1 — Windows only.

Polls KakaoTalk PC via kakaotalk-mcp (controller.read_chat_messages +
parser.parse_chat_text) every polling_interval_seconds, filters with
keyword v2, and records:
  1) Full original text for EVERY new message -> share_dir/raw/<date>.jsonl
  2) Tier1 / Tier2 / photo-only rows -> share_dir/ng_new.csv (full text, no truncation)
  3) Same rows -> Google Sheets NG Tracker, when credentials.json exists
  4) Photo-only messages -> share_dir/photos/<date>/ via KakaoTalk cache
     (cache is NOT per-room — labelled as recent-cache, never claimed exact)

Auto-send is OFF. Reading only.
Run with --gui for the folder-picker launcher, or --config config.json for CLI.
"""
import csv
import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from .archive import archive_message
from .filter import classify, extract_process, extract_skid
from .reader import download_photos, read_room
from .state import load_state, save_state

def _msg_hash(room, msg):
    key = f"{room}|{msg.get('time','')}|{msg.get('sender','')}|{msg.get('text','')}"
    return hashlib.sha256(key.encode()).hexdigest()

def _today():
    return datetime.now().strftime("%Y-%m-%d")

def process_message(cfg, share_dir, room, msg, seen, out_csv):
    h = _msg_hash(room, msg)
    if h in seen:
        return None
    seen.add(h)
    # 1) Full original text, always — even if no keyword matches.
    raw_path = archive_message(share_dir, room, msg)
    text = msg.get("text", "")
    is_photo = bool(msg.get("is_photo"))
    # Photo-only: text is exactly "사진" (or empty). It must be recorded,
    # even with no content — content may follow within 5 minutes.
    if is_photo or text.strip() == "사진":
        tier, matched = "photo-only", ["사진"]
    else:
        tier, matched = classify(text)
    if not tier:
        return None
    photo_dir = ""
    if is_photo:
        photo_dir = str(Path(share_dir) / "photos" / _today())
        try:
            downloaded = download_photos(room, photo_dir, max_images=5)
            photo_dir = f"{photo_dir} ({len(downloaded)}장, 최근 캐시 — 방 구분 불가)"
        except Exception as e:
            photo_dir = f"{photo_dir} (다운로드 실패: {e})"
    summary = text[:120].replace("\n", " / ") if text else "사진만 올라옴, 내용 확인 필요"
    row = [
        msg.get("time", ""), room, msg.get("sender", ""), extract_process(text),
        extract_skid(text), summary, text,  # full text, no truncation
        "있음" if is_photo else "", tier,
        "미정", "사진 내용 설명 없음" if is_photo else "",
        "사진이 어떤 불량인지 확인 필요" if is_photo else "",
        "알람 대기" if tier == "Tier1" else "요약 대기",
    ]
    with out_csv.open("a", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerow(row)
    # 3) Sheets, best-effort — CSV + raw JSONL are the fallback.
    try:
        from .sheets import append_rows
        if Path("credentials.json").exists():
            append_rows([row])
    except Exception as e:
        print(f"[sheets] append failed, CSV kept: {e}", file=sys.stderr)
    print(f"[{tier}] {room} {msg.get('sender','')}: {matched} raw={raw_path}")
    return row

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--gui", action="store_true", help="폴더 선택 GUI로 실행")
    args = ap.parse_args()
    # v1.3 fix: double-clicking the exe passes no args and there is no
    # config.json next to it, so the old code crashed instantly with no
    # window at all. Default to the GUI unless a config is explicitly given.
    if args.gui or args.config is None or not Path(args.config).exists():
        from .gui import run_gui
        run_gui()
        return
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    interval = int(cfg.get("polling_interval_seconds", 20))
    share_dir = Path(cfg.get("share_dir", "C:/kakao_share"))
    share_dir.mkdir(parents=True, exist_ok=True)
    out_csv = share_dir / "ng_new.csv"
    state = load_state()
    seen = set(state.get("seen_hashes", []))
    print(f"kakao-monitor v1.2 started. rooms={cfg['rooms']} interval={interval}s out={out_csv}")
    print("원문은 raw/<날짜>.jsonl에 전문 그대로, 사진은 photos/<날짜>/에 저장합니다.")
    status_path = share_dir / "status.json"
    log_path = share_dir / "monitor.log"
    def _log_line(s):
        line = f"{datetime.now():%Y-%m-%d %H:%M:%S} {s}"
        print(line, flush=True)
        try:
            with log_path.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass
    _log_line(f"시작. 방={cfg['rooms']} 간격={interval}초")
    while True:
        total_read = 0
        total_new = 0
        last_error = ""
        for room in cfg["rooms"]:
            try:
                msgs = read_room(room)
                total_read += len(msgs)
                before = len(seen)
                for m in msgs:
                    if process_message(cfg, share_dir, room, m, seen, out_csv):
                        total_new += 1
                _log_line(f"{room}: 읽은 메시지 {len(msgs)}개, 새로 본 메시지 {len(seen)-before}개")
            except Exception as e:
                last_error = str(e)
                _log_line(f"{room}: 읽기 실패 — {e}")
                continue
        status = {"last_poll": datetime.now().isoformat(), "messages_read": total_read,
                  "new_records": total_new, "seen_total": len(seen),
                  "last_error": last_error, "rooms": cfg["rooms"]}
        try:
            status_path.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass
        save_state({"seen_hashes": sorted(seen)[-5000:]})
        time.sleep(interval)

if __name__ == "__main__":
    main()
