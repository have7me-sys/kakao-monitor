"""kakao-monitor entry point — Windows only.

Polls KakaoTalk PC via kakaotalk-mcp every polling_interval_seconds,
filters with keyword v2, writes Tier1/Tier2 rows to C:/kakao_share/ng_new.csv
and, when credentials.json exists, to Google Sheets NG Tracker.

Auto-send is OFF by default. Do not enable it without the user's approval.
Reading is the default. Sending a message in a room needs explicit approval.
"""
import csv
import hashlib
import json
import time
from datetime import datetime
from pathlib import Path

from .filter import classify, extract_process, extract_skid
from .state import load_state, save_state

# NOTE: kakaotalk-mcp is an MCP server. In v1 the watcher calls its
# read path through the MCP client on the same PC (Claude Desktop / CLI).
# The exact Win32 read is delegated to kakaotalk-mcp — do not re-implement
# scraping here. PC testing must confirm kakao_read_messages works for
# the three rooms before enabling the loop for all rooms.
# TODO(PC test): wire read_new_messages(room) to the MCP tool and verify
# with one room (구매공정방) for one day before expanding to three rooms.

def read_new_messages(room):
    """Placeholder — replace with the kakaotalk-mcp read call on the PC.
    Returns a list of dicts: {time, sender, text}.
    """
    raise NotImplementedError(
        "PC test required: wire this to kakaotalk-mcp kakao_read_messages "
        f"for room {room!r} on the dedicated Windows PC."
    )

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.json")
    args = ap.parse_args()
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    interval = int(cfg.get("polling_interval_seconds", 20))
    share_dir = Path(cfg.get("share_dir", "C:/kakao_share"))
    share_dir.mkdir(parents=True, exist_ok=True)
    out_csv = share_dir / "ng_new.csv"
    state = load_state()
    seen = set(state.get("seen_hashes", []))
    print(f"kakao-monitor started. rooms={cfg['rooms']} interval={interval}s out={out_csv}")
    while True:
        for room in cfg["rooms"]:
            try:
                msgs = read_new_messages(room)
            except NotImplementedError as e:
                print(e)
                print("Stopping: wire the MCP read call first, then re-run.")
                return
            for m in msgs:
                h = hashlib.sha256(f"{room}|{m['time']}|{m['sender']}|{m['text']}".encode()).hexdigest()
                if h in seen:
                    continue
                seen.add(h)
                tier, matched = classify(m["text"])
                if not tier:
                    continue
                row = [m["time"], room, m["sender"], extract_process(m["text"]), extract_skid(m["text"]), m["text"][:120].replace("\n", " / "), m["text"][:500].replace("\n", " / "), "있음" if "사진" in m["text"] else "", tier, "미정", "", "", "알람 대기" if tier == "Tier1" else "요약 대기"]
                with out_csv.open("a", newline="", encoding="utf-8-sig") as f:
                    csv.writer(f).writerow(row)
                print(f"[{tier}] {room} {m['sender']}: {matched}")
        save_state({"seen_hashes": sorted(seen)[-5000:]})
        time.sleep(interval)

if __name__ == "__main__":
    main()
