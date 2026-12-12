"""Simple launcher GUI (tkinter, Windows).

No config.json editing needed:
  - Folder picker for the share folder (default C:/kakao_share, where
    ng_new.csv, raw/ and photos/ are written — usually a Google Drive folder)
  - Room list: tick the 3 rooms, or type an exact window title
  - Polling interval, Start / Stop, live log

Drag-and-drop of a folder needs tkinterdnd2, which is not bundled,
so the picker button is the reliable path. You can also paste a folder
path into the entry field.
"""
import json
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext

CONFIG_PATH = Path("config.json")
DEFAULT_ROOMS = ["[LSE] Link Support", "[LS] AZ Encl 라인 이슈", "구매공정 80명방"]

def load_config():
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return {"rooms": DEFAULT_ROOMS, "polling_interval_seconds": 20,
            "spreadsheet_id": "1TzMRdXDtrE6FyuWPs6mo8wP7jT94D4HsPRQh_R_i4Rg",
            "share_dir": "C:/kakao_share", "alarm_hours": "07:00-23:00", "auto_send": False}

def run_gui():
    cfg = load_config()
    root = tk.Tk()
    root.title("kakao-monitor — Arizona ESS")
    root.geometry("560x520")

    tk.Label(root, text="저장 폴더 (ng_new.csv / 원문 / 사진이 여기에 쌓입니다)").pack(anchor="w", padx=10, pady=(10, 0))
    share_var = tk.StringVar(value=cfg.get("share_dir", "C:/kakao_share"))
    row = tk.Frame(root); row.pack(fill="x", padx=10)
    tk.Entry(row, textvariable=share_var).pack(side="left", fill="x", expand=True)
    tk.Button(row, text="폴더 선택", command=lambda: share_var.set(filedialog.askdirectory() or share_var.get())).pack(side="left", padx=5)

    tk.Label(root, text="모니터링할 방 (정확한 창 제목)").pack(anchor="w", padx=10, pady=(10, 0))
    room_vars = {}
    for r in DEFAULT_ROOMS:
        v = tk.BooleanVar(value=r in cfg.get("rooms", DEFAULT_ROOMS))
        room_vars[r] = v
        tk.Checkbutton(root, text=r, variable=v).pack(anchor="w", padx=20)
    extra_var = tk.StringVar()
    tk.Entry(root, textvariable=extra_var).pack(fill="x", padx=10, pady=5)
    tk.Label(root, text="위 목록에 없는 방은 여기에 정확한 창 제목을 입력하세요.").pack(anchor="w", padx=10)

    tk.Label(root, text="폴링 간격 (초, 권장 10~30)").pack(anchor="w", padx=10)
    interval_var = tk.StringVar(value=str(cfg.get("polling_interval_seconds", 20)))
    tk.Entry(root, textvariable=interval_var, width=10).pack(anchor="w", padx=10)

    status_var = tk.StringVar(value="대기 중 — 시작을 누르세요.")
    tk.Label(root, textvariable=status_var, fg="blue").pack(anchor="w", padx=10)

    def _check_rooms():
        try:
            from .reader import check_kakao_running, list_rooms
            running = check_kakao_running()
            rooms = list_rooms()
            log.insert("end", f"카톡 실행 중: {running.get('running')} / 열린 방: {rooms}\n")
            log.see("end")
            if not rooms:
                log.insert("end", "열린 방이 없어요. 카톡 PC에서 방 3개를 별도 창으로 열어두세요.\n")
                log.see("end")
        except Exception as e:
            log.insert("end", f"방 확인 실패: {e}\n")
            log.see("end")
    tk.Button(root, text="방 확인 (카톡이 열려 있는지, 방 제목이 뭔지)", command=_check_rooms).pack(pady=5)

    log = scrolledtext.ScrolledText(root, height=12)
    log.pack(fill="both", expand=True, padx=10, pady=10)
    log.insert("end", "시작을 누르면 모니터링이 시작됩니다. 카톡 PC에서 방 3개를 별도 창으로 열어두세요.\n")
    log.insert("end", "아무 일도 안 일어나면: 1) 방 확인 버튼을 눌러 방 제목이 맞는지 보고, 2) 저장 폴더의 monitor.log를 확인하세요.\n")

    _log_pos = {"pos": 0}
    def _refresh_log():
        # Monitoring loop writes share_dir/monitor.log + status.json every poll.
        # GUI reads them back so the user can see what is actually happening.
        try:
            share = Path(share_var.get() or "C:/kakao_share")
            lp = share / "monitor.log"
            if lp.exists():
                lines = lp.read_text(encoding="utf-8", errors="ignore").splitlines()
                new = lines[_log_pos["pos"]:]
                _log_pos["pos"] = len(lines)
                for ln in new:
                    log.insert("end", ln + "\n")
                if new:
                    log.see("end")
            sp = share / "status.json"
            if sp.exists():
                st = json.loads(sp.read_text(encoding="utf-8"))
                status_var.set(f"마지막 확인 {st.get('last_poll','')} / 읽은 메시지 {st.get('messages_read',0)}개 / 오류: {st.get('last_error','없음')}")
        except Exception:
            pass
        root.after(2000, _refresh_log)
    root.after(2000, _refresh_log)

    stop_flag = {"stop": False}
    def _save_and_start():
        rooms = [r for r, v in room_vars.items() if v.get()]
        if extra_var.get().strip():
            rooms.append(extra_var.get().strip())
        cfg2 = dict(cfg, rooms=rooms, share_dir=share_var.get(),
                    polling_interval_seconds=int(interval_var.get() or 20))
        CONFIG_PATH.write_text(json.dumps(cfg2, ensure_ascii=False, indent=2), encoding="utf-8")
        log.insert("end", f"config.json 저장됨. 방: {rooms}\n")
        stop_flag["stop"] = False
        def _run():
            import sys
            sys.argv = ["kakao-monitor", "--config", str(CONFIG_PATH)]
            from .__main__ import main
            try:
                main()
            except Exception as e:
                log.insert("end", f"중지됨: {e}\n")
        threading.Thread(target=_run, daemon=True).start()
    tk.Button(root, text="모니터링 시작", command=_save_and_start).pack(pady=5)
    tk.Button(root, text="중지 (창을 닫으면 중지됩니다)", command=lambda: root.destroy()).pack(pady=5)
    root.mainloop()
