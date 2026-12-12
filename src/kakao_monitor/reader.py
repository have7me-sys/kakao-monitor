"""Real KakaoTalk PC reader — wraps kronenz/kakaotalk-mcp.

Uses the library directly (not the MCP server):
  kakao_mcp.controller.read_chat_messages(room) -> {"success": bool, "raw_text": str}
  kakao_mcp.parser.parse_chat_text(raw_text) -> {"messages": [{sender, time, text, is_photo, is_video, is_file, urls}]}
  kakao_mcp.controller.download_recent_images(room, output_dir, max_images)
  kakao_mcp.controller.list_chat_windows() / is_kakaotalk_running()

Windows only. On Linux/macOS the import fails and read_room() raises
a clear error instead of silently doing nothing.
"""
from pathlib import Path

def _controller():
    try:
        from kakao_mcp import controller, parser
    except ImportError as e:
        raise RuntimeError(
            "kakaotalk-mcp가 설치되지 않았거나 Windows가 아닙니다. "
            "전용 윈도우 PC에서 pip install kakaotalk-mcp 후 실행하세요."
        ) from e
    return controller, parser

def check_kakao_running():
    controller, _ = _controller()
    return controller.is_kakaotalk_running()

def list_rooms():
    controller, _ = _controller()
    return [w["title"] for w in controller.list_chat_windows()]

def read_room(room):
    """Return list of {time, sender, text, is_photo, is_video, urls, raw}."""
    controller, parser = _controller()
    result = controller.read_chat_messages(room)
    if not result.get("success"):
        raise RuntimeError(result.get("error", f"카톡 방 '{room}'을 읽지 못했습니다. 방이 별도 창으로 열려 있는지 확인하세요."))
    parsed = parser.parse_chat_text(result.get("raw_text", ""))
    out = []
    for m in parsed.get("messages", []):
        out.append({
            "time": m.get("time", ""),
            "sender": m.get("sender", ""),
            "text": m.get("text", ""),
            "is_photo": bool(m.get("is_photo")),
            "is_video": bool(m.get("is_video")),
            "urls": m.get("urls", []),
        })
    return out

def download_photos(room, output_dir, max_images=5):
    """Copy recent KakaoTalk cache images to output_dir.

    NOTE from kakaotalk-mcp: cache is NOT per-room. The copied images are
    the most recent cache images, not guaranteed to be from this room.
    The caller must label them as such, never claim an exact match.
    """
    controller, _ = _controller()
    result = controller.download_recent_images(room, str(Path(output_dir)), max_images=max_images)
    return result.get("images", [])
