import os, sys
sys.path.insert(0, os.path.abspath("src"))
from part1_ingest_chunk import extract_text, make_stable_id

def test_stable_id_is_deterministic():
    assert make_stable_id("leave_policy.pdf", 1, 0) == make_stable_id("leave_policy.pdf", 1, 0)
    assert make_stable_id("leave_policy.pdf", 1, 0) != make_stable_id("leave_policy.pdf", 1, 1)

def test_extract_text_handles_txt_file(tmp_path):
    sample = tmp_path / "sample.txt"
    sample.write_text("Hello semantic search", encoding="utf-8")
    sections, status = extract_text(str(sample))
    assert status == "ok" and len(sections) == 1 and "semantic search" in sections[0][1]
