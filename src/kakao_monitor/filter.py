"""Keyword v2 filter — pure functions, no KakaoTalk / Sheets I/O.

Tier1: single keyword alone triggers an alarm.
Tier2: only with a defect context (Tier1 word, or NG-related context).
Exclusions win over both.
"""
import re

TIER1 = ["NG", "불량", "OQC", "IQC", "LQC", "정지", "Hold", "긴급", "Critical", "재발", "5번째 발생", "세번째"]
TIER2 = ["missing", "cable", "케이블", "door", "도어", "paint", "페인트", "water", "누수", "수밀", "EOL", "체결", "볼트", "라벨", "바코드", "QR", "MES", "DHCP", "PLC", "conduit", "간섭", "보류", "격리", "선별", "재작업", "결함", "오류", "이상"]
EXCLUSIONS = ["not NG", "not a defect", "불량이 아니에요", "NG가 아니에요", "패스했습니다"]

def _word_match(text, keyword):
    if keyword.isascii() and keyword.isalpha():
        return re.search(r"\b" + re.escape(keyword) + r"\b", text, re.I) is not None
    return keyword.lower() in text.lower()

def classify(text):
    """Return (tier, matched_keywords). tier is 'Tier1', 'Tier2', or None."""
    if not text or not text.strip():
        return None, []
    if text.strip().startswith("사진"):
        return "photo-only", []
    for ex in EXCLUSIONS:
        if ex.lower() in text.lower():
            # '패스했습니다' alone is excluded; with a Tier1 word it still counts
            if ex == "패스했습니다" and any(_word_match(text, k) for k in TIER1):
                continue
            return None, [ex]
    tier1 = [k for k in TIER1 if _word_match(text, k)]
    if tier1:
        return "Tier1", tier1
    tier2 = [k for k in TIER2 if _word_match(text, k)]
    if tier2:
        return "Tier2", tier2
    return None, []

def extract_skid(text):
    m = re.search(r"(MRK[0-9A-Z]+|KEA\d+|KAA\d+|TEE\s*\d+)", text)
    return m.group(0) if m else ""

def extract_process(text):
    for p in ["IQC", "LQC", "OQC", "EOL", "주수", "BPU"]:
        if p in text:
            return p
    return ""
