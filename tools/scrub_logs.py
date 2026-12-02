"""Remove personal paths from run logs before they are committed.

    python tools/scrub_logs.py            # rewrites results/**/*.log in place

Replaces the repo's absolute location with <repo> and any home folder with ~.
Numbers and messages are untouched.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = [
    # .../<anything>/(think-enough|planning-budget|lewm-budget)  ->  <repo>
    (re.compile(r"(?:[A-Za-z]:[\\/]|/mnt/[a-z]/|/home/[^/\s]+/|/c/)[^\n\"']*?"
                r"(?:think-enough|planning-budget|lewm-budget)"), "<repo>"),
    (re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s]+"), "~"),       # C:\Users\name
    (re.compile(r"/mnt/[a-z]/Users/[^/\s]+"), "~"),                  # /mnt/c/Users/name
    (re.compile(r"/c/Users/[^/\s]+"), "~"),                          # /c/Users/name
    (re.compile(r"/home/[^/\s]+"), "~"),                             # /home/name
]


def scrub(text):
    for pattern, new in RULES:
        text = pattern.sub(new, text)
    return text


if __name__ == "__main__":
    for path in sorted((ROOT / "results").rglob("*.log")):
        old = path.read_text(encoding="utf-8", errors="replace")
        new = scrub(old)
        if new != old:
            path.write_text(new, encoding="utf-8")
            print("scrubbed", path.relative_to(ROOT))
