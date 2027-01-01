"""Report additions/removals to the two local feeds; never edit them."""
import os
import re
import subprocess
from pathlib import Path

def before_set(revision, path):
    if not revision or not re.fullmatch(r"[0-9a-f]{40}", revision) or revision == "0" * 40:
        return None
    read = subprocess.run(["git", "show", f"{revision}:{path}"], capture_output=True, text=True)
    return set(read.stdout.splitlines()) if read.returncode == 0 else None

def main():
    base = os.getenv("RULE_BASE", "")
    lines = ["## Local rule changes", ""]
    for channel in ("stable", "beta"):
        path = f"{channel}/ads-tracking.list"
        current = set(Path(path).read_text().splitlines())
        previous = before_set(base, path)
        lines.append(f"### {channel}: {len(current)} entries")
        if previous is None:
            lines.append("No previous revision available; initial inventory only.")
        else:
            added, removed = sorted(current - previous), sorted(previous - current)
            lines.append(f"Added {len(added)}; removed {len(removed)}.")
            for title, values in (("Added", added), ("Removed", removed)):
                if values:
                    lines.extend([f"**{title} (first 20):**", ""])
                    lines.extend(f"- {value}" for value in values[:20])
        lines.append("")
    output = "\n".join(lines)
    print(output)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(output + "\n")

if __name__ == "__main__":
    main()
