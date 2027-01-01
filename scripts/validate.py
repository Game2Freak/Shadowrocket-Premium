from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PATTERN = re.compile(r"\.(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")
PRIVATE_SUFFIXES = (".local", ".localhost", ".internal", ".arpa", ".lan", ".home", ".test", ".invalid", ".example", ".onion")
# A limited guardrail, not a guarantee of compatibility.
PROTECTED = {
    "apple.com", "icloud.com", "accounts.google.com", "google.com",
    "microsoft.com", "live.com", "login.microsoftonline.com",
    "github.com", "githubusercontent.com", "cloudflare.com", "quad9.net",
    "amazon.com", "amazon.co.uk", "plex.tv", "home-assistant.io", "duckdns.org",
}

def validate(lines, label):
    if not lines or lines != sorted(set(lines)):
        raise ValueError(f"{label}: empty, duplicate, or unsorted entries")
    entries = set(lines)
    for line in lines:
        if len(line) > 254 or not PATTERN.fullmatch(line) or line.endswith(PRIVATE_SUFFIXES):
            raise ValueError(f"{label}: invalid domain suffix {line!r}")
        domain = line[1:]
        if any(host == domain or host.endswith("." + domain) for host in PROTECTED):
            raise ValueError(f"{label}: protected domain would be blocked: {line}")
        labels = domain.split(".")
        for i in range(1, len(labels) - 1):
            if "." + ".".join(labels[i:]) in entries:
                raise ValueError(f"{label}: redundant suffix {line}")
    return entries

def main():
    feeds = {}
    for channel in ("stable", "beta"):
        path = ROOT / channel / "ads-tracking.list"
        lines = path.read_text(encoding="utf-8").splitlines()
        feeds[channel] = validate(lines, str(path))
        print(f"{channel}: {len(lines)} domain suffixes validated")
    print(f"beta-only: {len(feeds['beta'] - feeds['stable'])}; stable-only: {len(feeds['stable'] - feeds['beta'])}")

if __name__ == "__main__":
    main()
