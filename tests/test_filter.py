from kakao_monitor.filter import classify, extract_process, extract_skid

def test_tier1_ng():
    assert classify("NG on skid# MRK00737AAKEA260617002")[0] == "Tier1"

def test_tier1_oqc():
    assert classify("NG at OQC")[0] == "Tier1"

def test_exclusion_not_ng():
    assert classify("This is not NG, it is normal.")[0] is None

def test_exclusion_korean():
    assert classify("불량이 아니에요")[0] is None

def test_tier2_missing():
    assert classify("Missing saddle pop holes")[0] == "Tier2"

def test_photo_only():
    assert classify("사진")[0] == "photo-only"

def test_skid_and_process():
    t = "Date: 08/12 PROCESSS: IQC Issue: no pop holes SKID: MRK00689AA"
    assert extract_skid(t) == "MRK00689AA"
    assert extract_process(t) == "IQC"
