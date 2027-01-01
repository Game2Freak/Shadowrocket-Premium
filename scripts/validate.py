from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
pattern = re.compile(r"\.(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")
for channel in ("stable", "beta"):
    path = root / channel / "ads-tracking.list"
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines, f"{path}: empty"
    assert lines == sorted(set(lines)), f"{path}: duplicates or unsorted"
    for line in lines:
        assert len(line) <= 254 and pattern.fullmatch(line), f"{path}: invalid domain {line!r}"
        assert not line.endswith((".local", ".localhost", ".internal", ".arpa", ".lan", ".home", ".test", ".invalid")), f"{path}: non-public suffix {line!r}"
    print(f"{channel}: {len(lines)} domain suffixes validated")
